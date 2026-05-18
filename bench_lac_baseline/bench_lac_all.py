#!/usr/bin/env python3
"""One-command LAC baseline workflow for reference and AVX2/optimized paths."""
from __future__ import annotations

import csv
import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "bench_lac_baseline" / "results"
BUILD_ROOT = RESULTS / "build"
LOGS = RESULTS / "logs"
BENCH_C = ROOT / "bench_lac_baseline" / "bench_lac_baseline.c"
LOCAL_CORRECTNESS_C = ROOT / "bench_lac_baseline" / "local_correctness.c"
CSV_PATH = RESULTS / "lac_all.csv"
SUMMARY_PATH = RESULTS / "lac_all_summary.md"
FAMILIES = {"v3a": {"root": "LAC-v3a", "q": 251}, "v3b": {"root": "LAC-v3b", "q": 256}}
LEVELS = ("128", "192", "256")
CSV_COLUMNS = [
    "Family", "Level", "q", "implementation", "pk_bytes", "ct_bytes", "sk_bytes",
    "ss_bytes", "build_status", "kat_status", "correctness_status", "iterations",
    "KG_kCycles", "Enc_kCycles", "Dec_kCycles", "timing_method", "compiler",
    "flags", "commit", "branch", "dirty_before", "dirty_after", "source_dir",
    "build_command", "notes",
]
OBJECTS = ["ake.o", "ke.o", "kem.o", "encrypt.o", "ecc.o", "bch.o", "bin-lwe.o", "rand.o", "rng.o", "aes256ctr.o"]
AVX_PATTERNS = ("-mavx2", "-mbmi2", "-mpclmul", "-maes", "-march=native", "immintrin.h", "__m256i", "_mm256_")
OPT_NAMES = ("intel64", "x86", "avx", "avx2", "opt", "optimized")


@dataclass
class DirAudit:
    family: str
    path: Path
    rel: str
    cflags: str
    link_libs: str
    has_avx_signal: bool
    has_optimized_name: bool
    is_reference: bool
    is_avx_or_optimized: bool
    reasons: List[str] = field(default_factory=list)


@dataclass
class Row:
    family: str
    level: str
    q: int
    implementation: str
    pk_bytes: str = ""
    ct_bytes: str = ""
    sk_bytes: str = ""
    ss_bytes: str = ""
    build_status: str = "not_run"
    kat_status: str = "not_run"
    correctness_status: str = "not_run"
    iterations: str = ""
    kg: str = ""
    enc: str = ""
    dec: str = ""
    timing_method: str = "rdtscp median per-operation cycle samples"
    compiler: str = ""
    flags: str = ""
    commit: str = ""
    branch: str = ""
    dirty_before: str = ""
    dirty_after: str = ""
    source_dir: str = ""
    build_command: str = ""
    notes: List[str] = field(default_factory=list)

    def as_csv(self) -> List[str]:
        return [
            self.family, self.level, str(self.q), self.implementation, self.pk_bytes,
            self.ct_bytes, self.sk_bytes, self.ss_bytes, self.build_status, self.kat_status,
            self.correctness_status, self.iterations, self.kg, self.enc, self.dec,
            self.timing_method, self.compiler, self.flags, self.commit, self.branch,
            self.dirty_before, self.dirty_after, self.source_dir, self.build_command,
            "; ".join(n for n in self.notes if n),
        ]


def run(cmd: List[str], cwd: Optional[Path] = None) -> Tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    return proc.returncode, proc.stdout


def shell_join(parts: Iterable[str]) -> str:
    return " ".join(parts)


def git_status_short() -> str:
    return run(["git", "status", "--short"], ROOT)[1].strip() or "clean"


def dirty_label(status: str) -> str:
    return "clean" if status == "clean" else "dirty"


def parse_make_var(makefile: Path, name: str) -> str:
    if not makefile.exists():
        return ""
    pattern = re.compile(rf"^{re.escape(name)}\s*=\s*(.*)$", re.IGNORECASE)
    for line in makefile.read_text(errors="ignore").splitlines():
        m = pattern.match(line.strip())
        if m:
            return m.group(1).strip()
    return ""


def parse_link_libs(makefile: Path) -> str:
    if not makefile.exists():
        return ""
    libs: List[str] = []
    for line in makefile.read_text(errors="ignore").splitlines():
        if "gcc -o lac" in line:
            libs.extend(re.findall(r"-l\S+", line))
    return " ".join(dict.fromkeys(libs))


def scan_sources_for_avx(path: Path) -> List[str]:
    hits: List[str] = []
    for src in path.glob("*.[ch]"):
        text = src.read_text(errors="ignore")
        for pat in AVX_PATTERNS:
            if pat in text:
                hits.append(f"{src.name}:{pat}")
                break
    return hits


def audit_directories() -> Dict[str, List[DirAudit]]:
    audits: Dict[str, List[DirAudit]] = {family: [] for family in FAMILIES}
    for family, meta in FAMILIES.items():
        fam_root = ROOT / meta["root"]
        if not fam_root.is_dir():
            continue
        for path in sorted(p for p in fam_root.iterdir() if p.is_dir() and (p / "Makefile").exists()):
            rel = str(path.relative_to(ROOT))
            cflags = parse_make_var(path / "Makefile", "cflags")
            link_libs = parse_link_libs(path / "Makefile")
            lower_rel = rel.lower()
            name_reasons = [name for name in OPT_NAMES if name in lower_rel]
            avx_hits = scan_sources_for_avx(path)
            flag_hits = [pat for pat in AVX_PATTERNS if pat.startswith("-") and pat in cflags]
            has_avx_signal = bool(avx_hits or flag_hits)
            has_optimized_name = bool(name_reasons)
            is_reference = (path.name == "ref") and not has_avx_signal and not has_optimized_name
            is_avx_or_optimized = has_avx_signal or has_optimized_name
            reasons: List[str] = []
            if flag_hits:
                reasons.append("flags " + ",".join(flag_hits))
            if avx_hits:
                reasons.append("source " + ",".join(avx_hits[:4]))
            if name_reasons:
                reasons.append("directory name " + ",".join(name_reasons))
            if is_reference:
                reasons.append("scalar ref directory; no AVX2/intel64 flags or intrinsics detected")
            audits[family].append(DirAudit(family, path, rel, cflags, link_libs, has_avx_signal, has_optimized_name, is_reference, is_avx_or_optimized, reasons))
    return audits


def select_dirs(audits: Dict[str, List[DirAudit]]) -> Dict[Tuple[str, str], Optional[DirAudit]]:
    selected: Dict[Tuple[str, str], Optional[DirAudit]] = {}
    for family, dirs in audits.items():
        refs = [d for d in dirs if d.is_reference]
        selected[(family, "reference")] = refs[0] if refs else None
        avx_dirs = [d for d in dirs if d.has_avx_signal]
        opt_dirs = [d for d in dirs if d.is_avx_or_optimized]
        if avx_dirs:
            selected[(family, "avx2")] = sorted(avx_dirs, key=lambda d: ("avx" not in d.path.name.lower(), d.rel))[0]
        elif opt_dirs:
            selected[(family, "avx2")] = sorted(opt_dirs, key=lambda d: d.rel)[0]
        else:
            selected[(family, "avx2")] = None
    return selected


def patch_level_header(header: Path, level: str) -> None:
    lines = header.read_text().splitlines()
    out: List[str] = []
    inserted = False
    for line in lines:
        if re.match(r"\s*#define\s+LAC(128|192|256|_LIGHT)\b", line):
            out.append("// " + line if not line.lstrip().startswith("//") else line)
            continue
        out.append(line)
        if line.strip() == "//security level" and not inserted:
            out.append(f"#define LAC{level}")
            inserted = True
    if not inserted:
        raise RuntimeError(f"could not find security-level marker in {header}")
    header.write_text("\n".join(out) + "\n")


def parse_key_values(output: str) -> Dict[str, str]:
    values: Dict[str, str] = {}
    for line in output.splitlines():
        if "=" in line:
            k, v = line.strip().split("=", 1)
            values[k] = v
    return values


def compile_helper(source: Path, exe: Path, build_dir: Path, cflags: str, iterations: int = 0) -> Tuple[int, str, str]:
    object_paths = [str(build_dir / obj) for obj in OBJECTS if (build_dir / obj).exists()]
    flags = cflags.split() if cflags else ["-O3", "-Wall", "-DNDEBUG"]
    cmd = ["gcc", *flags]
    if iterations:
        cmd.append(f"-DBENCH_ITERATIONS={iterations}")
    cmd.extend(["-I", str(build_dir), str(source), *object_paths, "-lcrypto", "-lz", "-lm", "-o", str(exe)])
    code, out = run(cmd)
    return code, out, shell_join(cmd)


def run_target(audit: DirAudit, implementation: str, level: str, meta: Dict[str, int], env: Dict[str, str], iterations: int) -> Row:
    build_dir = BUILD_ROOT / f"{audit.family}_LAC{level}_{implementation}_{audit.path.name}"
    log_prefix = LOGS / f"{audit.family}_LAC{level}_{implementation}"
    row = Row(
        family=audit.family,
        level=level,
        q=meta["q"],
        implementation=implementation,
        compiler=env["compiler"],
        flags=audit.cflags,
        commit=env["commit"],
        branch=env["branch"],
        dirty_before=env["dirty_before"],
        source_dir=audit.rel,
        build_command=f"make -C {build_dir.relative_to(ROOT)} clean && make -C {build_dir.relative_to(ROOT)}",
    )
    try:
        if build_dir.exists():
            shutil.rmtree(build_dir)
        shutil.copytree(audit.path, build_dir)
        patch_level_header(build_dir / "lac_param.h", level)
    except Exception as exc:  # noqa: BLE001 - keep next targets running
        row.build_status = "fail"
        row.kat_status = "not_run"
        row.correctness_status = "not_run"
        row.notes.append(f"copy or level selection failed: {exc}")
        return row

    code_clean, out_clean = run(["make", "-C", str(build_dir), "clean"])
    code_make, out_make = run(["make", "-C", str(build_dir)])
    (log_prefix.with_name(log_prefix.name + "_make.log")).write_text(out_clean + out_make)
    if code_clean != 0 or code_make != 0:
        row.build_status = "fail"
        row.kat_status = "not_run"
        row.correctness_status = "not_run"
        row.notes.append("make failed; see make log")
        return row
    row.build_status = "pass"

    lac = build_dir / "lac"
    if lac.exists():
        code_kat, out_kat = run([str(lac), "correctness"])
        (log_prefix.with_name(log_prefix.name + "_kat.log")).write_text(out_kat)
        row.kat_status = "pass" if code_kat == 0 and "error block:0" in out_kat else "fail"
        if row.kat_status != "pass":
            row.notes.append("repository correctness/KAT harness failed or had unexpected output")
    else:
        row.kat_status = "not_available"
        row.notes.append("repository lac correctness harness not available")

    local_exe = build_dir / "local_correctness"
    code_lc_build, out_lc_build, lc_cmd = compile_helper(LOCAL_CORRECTNESS_C, local_exe, build_dir, audit.cflags)
    (log_prefix.with_name(log_prefix.name + "_local_correctness_build.log")).write_text(lc_cmd + "\n" + out_lc_build)
    if code_lc_build != 0:
        row.correctness_status = "fail"
        row.notes.append("local correctness build failed")
    else:
        code_lc, out_lc = run([str(local_exe)])
        (log_prefix.with_name(log_prefix.name + "_local_correctness.log")).write_text(out_lc)
        row.correctness_status = "pass" if code_lc == 0 and "LOCAL_CORRECTNESS=pass" in out_lc else "fail"
        if row.correctness_status != "pass":
            row.notes.append("local KEM API correctness failed")

    bench_exe = build_dir / "bench_lac_baseline"
    code_bench_build, out_bench_build, bench_cmd = compile_helper(BENCH_C, bench_exe, build_dir, audit.cflags, iterations)
    (log_prefix.with_name(log_prefix.name + "_bench_build.log")).write_text(bench_cmd + "\n" + out_bench_build)
    if code_bench_build != 0:
        row.notes.append("benchmark build failed")
        return row
    code_bench, out_bench = run([str(bench_exe)])
    (log_prefix.with_name(log_prefix.name + "_bench.log")).write_text(out_bench)
    if code_bench != 0:
        row.notes.append("benchmark run failed")
        return row

    vals = parse_key_values(out_bench)
    row.pk_bytes = vals.get("CRYPTO_PUBLICKEYBYTES", "")
    row.ct_bytes = vals.get("CRYPTO_CIPHERTEXTBYTES", "")
    row.sk_bytes = vals.get("CRYPTO_SECRETKEYBYTES", "")
    row.ss_bytes = vals.get("CRYPTO_BYTES", "")
    row.iterations = vals.get("ITERATIONS", str(iterations))
    row.kg = vals.get("KG_KCYCLES_MEDIAN", "")
    row.enc = vals.get("ENC_KCYCLES_MEDIAN", "")
    row.dec = vals.get("DEC_KCYCLES_MEDIAN", "")
    if not row.notes:
        row.notes.append("none")
    return row


def not_available_row(family: str, implementation: str, level: str, meta: Dict[str, int], env: Dict[str, str], reason: str) -> Row:
    return Row(
        family=family,
        level=level,
        q=meta["q"],
        implementation=implementation,
        build_status="not_available",
        kat_status="not_available",
        correctness_status="not_available",
        timing_method="not_available",
        compiler=env["compiler"],
        flags="",
        commit=env["commit"],
        branch=env["branch"],
        dirty_before=env["dirty_before"],
        source_dir="not_available",
        build_command="not_available",
        notes=[reason],
    )


def collect_env(iterations: int) -> Dict[str, str]:
    env = {
        "branch": run(["git", "branch", "--show-current"], ROOT)[1].strip(),
        "commit": run(["git", "rev-parse", "HEAD"], ROOT)[1].strip(),
        "git_status_before": git_status_short(),
        "compiler": run(["gcc", "--version"])[1].splitlines()[0],
        "uname": run(["uname", "-a"])[1].strip(),
        "platform": platform.platform(),
        "iterations": str(iterations),
    }
    lscpu = run(["lscpu"])[1]
    env["dirty_before"] = dirty_label(env["git_status_before"])
    env["cpu_model"] = "unknown"
    env["hypervisor"] = "unknown"
    for line in lscpu.splitlines():
        if line.startswith("Model name:"):
            env["cpu_model"] = line.split(":", 1)[1].strip()
        if line.startswith("Hypervisor vendor:"):
            env["hypervisor"] = line.split(":", 1)[1].strip()
    return env


def write_summary(rows: List[Row], audits: Dict[str, List[DirAudit]], selected: Dict[Tuple[str, str], Optional[DirAudit]], env: Dict[str, str], dirty_after: str, command: str) -> None:
    lines: List[str] = []
    lines.append("# LAC all-implementation benchmark summary")
    lines.append("")
    lines.append("## Important classification correction")
    lines.append("The previous `bench_lac_baseline/run_baseline.py` defaulted to the `avx` implementation directory. Those previous fast numbers therefore came from the optimized AVX2/intel64 path, not from scalar reference code, and they must not be cited as reference numbers.")
    lines.append("")
    lines.append("## Environment and provenance")
    lines.append(f"- CPU model: {env['cpu_model']}")
    lines.append(f"- OS and version: {env['uname']}")
    lines.append(f"- Compiler: {env['compiler']}")
    lines.append(f"- Branch: {env['branch']}")
    lines.append(f"- Commit: {env['commit']}")
    lines.append(f"- Git status before script run: `{dirty_label(env['git_status_before'])}`")
    lines.append(f"- Git status after script run: `{dirty_label(dirty_after)}`")
    lines.append(f"- Exact command used: `{command}`")
    lines.append(f"- Iterations: {env['iterations']}")
    lines.append("- Timing method: standalone `bench_lac_baseline/bench_lac_baseline.c`, `RDTSCP` per-operation cycle samples, median reported in kCycles.")
    lines.append("- Size mapping: `CRYPTO_PUBLICKEYBYTES`, `CRYPTO_CIPHERTEXTBYTES`, `CRYPTO_SECRETKEYBYTES`, and `CRYPTO_BYTES` are read from each copied build's `api.h`/`lac_param.h` through the compiled benchmark.")
    lines.append("")
    lines.append("## Directory audit")
    for family, dirs in audits.items():
        lines.append(f"### {family} source directories")
        if not dirs:
            lines.append("- none detected")
        for d in dirs:
            labels: List[str] = []
            if d.is_reference:
                labels.append("reference")
            if d.is_avx_or_optimized:
                labels.append("avx2_or_optimized")
            lines.append(f"- `{d.rel}`: {', '.join(labels) or 'unclassified'}; cflags `{d.cflags}`; reasons: {'; '.join(d.reasons) or 'none'}")
    lines.append("")
    lines.append("### Detected reference directories")
    refs = [d for dirs in audits.values() for d in dirs if d.is_reference]
    lines.extend([f"- `{d.rel}`" for d in refs] or ["- none"])
    lines.append("")
    lines.append("### Detected AVX2 or optimized directories")
    opts = [d for dirs in audits.values() for d in dirs if d.is_avx_or_optimized]
    lines.extend([f"- `{d.rel}` ({'; '.join(d.reasons)})" for d in opts] or ["- none"])
    lines.append("")
    lines.append("### Selected benchmark directories")
    for family in FAMILIES:
        for impl in ("reference", "avx2"):
            d = selected.get((family, impl))
            lines.append(f"- {family} {impl}: `{d.rel if d else 'not_available'}`")
    lines.append("")
    lines.append("## Unavailable targets")
    unavailable = [r for r in rows if r.build_status == "not_available"]
    if unavailable:
        for r in unavailable:
            lines.append(f"- {r.family} LAC-{r.level} {r.implementation}: {'; '.join(r.notes)}")
    else:
        lines.append("- none")
    lines.append("")
    lines.append("## Build commands and flags actually used")
    for r in rows:
        lines.append(f"- {r.family} LAC-{r.level} {r.implementation}: source `{r.source_dir}`; build `{r.build_command}`; flags `{r.flags}`")
    lines.append("")
    lines.append("## Results")
    lines.append("| Family | Level | q | implementation | build_status | kat_status | correctness_status | iterations | KG_kCycles | Enc_kCycles | Dec_kCycles | source_dir | notes |")
    lines.append("|---|---:|---:|---|---|---|---|---:|---:|---:|---:|---|---|")
    for r in rows:
        lines.append(f"| {r.family} | {r.level} | {r.q} | {r.implementation} | {r.build_status} | {r.kat_status} | {r.correctness_status} | {r.iterations} | {r.kg} | {r.enc} | {r.dec} | {r.source_dir} | {'; '.join(r.notes)} |")
    lines.append("")
    lines.append("## Suitability for Viper paper")
    lines.append("These rows include family, level, implementation class, source directory, build command, compiler flags, commit, timing method, and correctness status. They are useful as a local baseline, but should not be treated as paper-ready until rerun on the final evaluation machine with CPU pinning, fixed frequency/turbo policy, isolated cores, repeated trials, and a documented noise/variance analysis.")
    lines.append("")
    lines.append("## Reproducibility caveats")
    lines.append(f"- Hypervisor vendor reported by `lscpu`: {env['hypervisor']}.")
    lines.append("- This script does not pin CPU affinity, disable turbo boost, set a fixed CPU frequency, isolate the host/VM, or measure cross-run variance.")
    lines.append("- No TCHES2021 NTT-unfriendly multiplication optimization was imported, implemented, or tested.")
    lines.append("")
    SUMMARY_PATH.write_text("\n".join(lines))


def main() -> int:
    iterations = int(os.environ.get("ITERS", "1000"))
    if iterations < 1:
        raise SystemExit("ITERS must be positive")
    command = os.environ.get("LAC_BENCH_COMMAND", "bash scripts/bench_lac_all.sh")
    env = collect_env(iterations)

    audits = audit_directories()
    if not any(audits.values()):
        raise SystemExit("no LAC implementation directories found")
    selected = select_dirs(audits)

    if BUILD_ROOT.exists():
        shutil.rmtree(BUILD_ROOT)
    LOGS.mkdir(parents=True, exist_ok=True)
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)

    rows: List[Row] = []
    for family, meta in FAMILIES.items():
        for implementation in ("reference", "avx2"):
            audit = selected.get((family, implementation))
            for level in LEVELS:
                if audit is None:
                    reason = f"no {implementation} implementation directory available for {family} after source audit"
                    rows.append(not_available_row(family, implementation, level, meta, env, reason))
                    continue
                rows.append(run_target(audit, implementation, level, meta, env, iterations))

    dirty_after = git_status_short()
    for row in rows:
        row.dirty_after = dirty_label(dirty_after)

    RESULTS.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow(row.as_csv())
    write_summary(rows, audits, selected, env, dirty_after, command)
    print(f"Wrote {CSV_PATH.relative_to(ROOT)}")
    print(f"Wrote {SUMMARY_PATH.relative_to(ROOT)}")
    print(f"Logs in {LOGS.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

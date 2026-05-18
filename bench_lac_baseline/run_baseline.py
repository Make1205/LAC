#!/usr/bin/env python3
"""Build, test, and benchmark the original LAC v3a/v3b AVX KEMs.

The script never edits the repository implementation directories.  For each
family/level it copies the requested implementation directory to a results build
area, changes only the copied lac_param.h security-level selector, runs the
repository Makefile/correctness test, then links a standalone median-cycle KEM
benchmark against the copied original objects.
"""
from __future__ import annotations

import argparse
import csv
import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
BENCH_C = ROOT / "bench_lac_baseline" / "bench_lac_baseline.c"
FAMILIES = {
    "v3a": {"repo_dir": "LAC-v3a", "q": 251},
    "v3b": {"repo_dir": "LAC-v3b", "q": 256},
}
LEVELS = ("128", "192", "256")
OBJECTS = [
    "ake.o", "ke.o", "kem.o", "encrypt.o", "ecc.o", "bch.o", "bin-lwe.o",
    "rand.o", "rng.o", "aes256ctr.o",
]

@dataclass
class TargetResult:
    family: str
    level: str
    q: int
    source_dir: str
    build_dir: str
    build_command: str
    correctness_command: str
    bench_command: str
    build_status: str = "not-run"
    kat_status: str = "not-run"
    iterations: int = 0
    values: Dict[str, str] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


def run(cmd: List[str], cwd: Path | None = None, env: Dict[str, str] | None = None) -> Tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    return proc.returncode, proc.stdout


def patch_level_header(header: Path, level: str) -> None:
    text = header.read_text().splitlines()
    out: List[str] = []
    inserted = False
    for line in text:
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


def collect_env() -> Dict[str, str]:
    env: Dict[str, str] = {}
    env["branch"] = run(["git", "branch", "--show-current"], ROOT)[1].strip()
    env["commit"] = run(["git", "rev-parse", "HEAD"], ROOT)[1].strip()
    env["working_tree_status"] = run(["git", "status", "--short"], ROOT)[1].strip() or "clean"
    env["os"] = platform.platform()
    env["uname"] = run(["uname", "-a"])[1].strip()
    env["compiler"] = run(["gcc", "--version"])[1].splitlines()[0]
    lscpu = run(["lscpu"])[1]
    for line in lscpu.splitlines():
        if line.startswith("Model name:"):
            env["cpu_model"] = line.split(":", 1)[1].strip()
            break
    env.setdefault("cpu_model", "unknown")
    return env


def make_markdown(results: List[TargetResult], env_before: Dict[str, str], env_after: Dict[str, str], impl: str) -> str:
    lines: List[str] = []
    lines.append("# LAC baseline benchmark results")
    lines.append("")
    lines.append("These measurements use the original LAC implementation sources copied into a temporary build tree. Only the copied `lac_param.h` security-level selector is changed per target so the six requested parameter sets can be built; no cryptographic implementation source in the repository is modified.")
    lines.append("")
    lines.append("## Environment")
    lines.append(f"- CPU model: {env_before['cpu_model']}")
    lines.append(f"- OS: {env_before['uname']}")
    lines.append(f"- Compiler: {env_before['compiler']}")
    lines.append(f"- Branch: {env_before['branch']}")
    lines.append(f"- Commit: {env_before['commit']}")
    lines.append(f"- Working tree before run: {env_before['working_tree_status']}")
    lines.append(f"- Working tree after run: {env_after['working_tree_status']}")
    lines.append(f"- Implementation directory choice: `{impl}` (AVX2/intel64 performance path)")
    lines.append("- Repository Makefile build flags: `-O3 -Wall -mavx2 -maes -DNDEBUG`")
    lines.append("- Standalone benchmark build flags: `-O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=<iterations>` plus `-lcrypto` and, for v3a, `-lm` to match its AVX Makefile")
    lines.append("")
    lines.append("## Target directories")
    for r in results:
        lines.append(f"- LAC-{r.level}-{r.family}: `{r.source_dir}`; build copy `{r.build_dir}`")
    lines.append("")
    lines.append("## Results")
    lines.append("| Family | Level | q | pk_bytes | ct_bytes | sk_bytes | ss_bytes | build_status | kat_status | iterations | KG_kCycles | Enc_kCycles | Dec_kCycles | notes |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|")
    for r in results:
        v = r.values
        lines.append(
            f"| {r.family} | {r.level} | {r.q} | {v.get('CRYPTO_PUBLICKEYBYTES','n/a')} | "
            f"{v.get('CRYPTO_CIPHERTEXTBYTES','n/a')} | {v.get('CRYPTO_SECRETKEYBYTES','n/a')} | "
            f"{v.get('CRYPTO_BYTES','n/a')} | {r.build_status} | {r.kat_status} | {r.iterations or 'n/a'} | "
            f"{v.get('KG_KCYCLES_MEDIAN','n/a')} | {v.get('ENC_KCYCLES_MEDIAN','n/a')} | {v.get('DEC_KCYCLES_MEDIAN','n/a')} | {'; '.join(r.notes) or 'none'} |"
        )
    lines.append("")
    lines.append("## Commands")
    for r in results:
        lines.append(f"### {r.family} LAC-{r.level}")
        lines.append(f"- Build: `{r.build_command}`")
        lines.append(f"- Correctness/KAT: `{r.correctness_command}`")
        lines.append(f"- Benchmark: `{r.bench_command}`")
    lines.append("")
    lines.append("## Comparison summary")
    if all(r.build_status == "pass" and r.kat_status == "pass" for r in results):
        lines.append("- Both v3a and v3b compile and pass the repository correctness harness for LAC-128, LAC-192, and LAC-256 on this machine.")
    else:
        lines.append("- At least one target did not build or did not pass correctness; see the table above.")
    for level in LEVELS:
        a = next(r for r in results if r.family == "v3a" and r.level == level)
        b = next(r for r in results if r.family == "v3b" and r.level == level)
        if "KG_KCYCLES_MEDIAN" in a.values and "KG_KCYCLES_MEDIAN" in b.values:
            a_total = sum(float(a.values[k]) for k in ("KG_KCYCLES_MEDIAN", "ENC_KCYCLES_MEDIAN", "DEC_KCYCLES_MEDIAN"))
            b_total = sum(float(b.values[k]) for k in ("KG_KCYCLES_MEDIAN", "ENC_KCYCLES_MEDIAN", "DEC_KCYCLES_MEDIAN"))
            faster = "v3a" if a_total < b_total else "v3b"
            lines.append(f"- LAC-{level}: by summed median KEM operation cycles, {faster} is faster on this run (v3a {a_total:.3f} kCycles vs v3b {b_total:.3f} kCycles).")
    lines.append("- Use the matching original family as the baseline for any later optimization: v3a/q=251 for v3a comparisons and v3b/q=256 for v3b comparisons. Do not mix the two families.")
    lines.append("- Reproducibility issues: cycle counts were collected inside the current OS/VM environment with no CPU pinning or frequency control by this script. They are suitable as a local baseline, but paper-quality Viper comparisons should rerun under a pinned, isolated, frequency-controlled setup and report variance across repeated runs.")
    lines.append("- No TCHES2021 NTT-unfriendly multiplication optimization was imported, implemented, or tested in this baseline run.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=1000)
    parser.add_argument("--impl", choices=("avx", "opt", "ref"), default="avx")
    parser.add_argument("--results-dir", default="bench_lac_baseline/results")
    args = parser.parse_args()

    env_before = collect_env()

    results_dir = (ROOT / args.results_dir).resolve()
    build_root = results_dir / "build"
    logs_dir = results_dir / "logs"
    if results_dir.exists():
        shutil.rmtree(results_dir)
    build_root.mkdir(parents=True)
    logs_dir.mkdir(parents=True)

    results: List[TargetResult] = []

    for family, meta in FAMILIES.items():
        for level in LEVELS:
            src = ROOT / meta["repo_dir"] / args.impl
            build_dir = build_root / f"{family}_LAC{level}_{args.impl}"
            shutil.copytree(src, build_dir)
            patch_level_header(build_dir / "lac_param.h", level)
            r = TargetResult(
                family=family,
                level=level,
                q=meta["q"],
                source_dir=str(src.relative_to(ROOT)),
                build_dir=str(build_dir.relative_to(ROOT)),
                build_command=f"make -C {build_dir.relative_to(ROOT)} clean && make -C {build_dir.relative_to(ROOT)}",
                correctness_command=f"{build_dir.relative_to(ROOT)}/lac correctness",
                bench_command=f"gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS={args.iterations} -I {build_dir.relative_to(ROOT)} bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto{' -lm' if family == 'v3a' else ''} -o {build_dir.relative_to(ROOT)}/bench_lac_baseline && {build_dir.relative_to(ROOT)}/bench_lac_baseline",
            )

            code, out = run(["make", "-C", str(build_dir), "clean"])
            code2, out2 = run(["make", "-C", str(build_dir)])
            (logs_dir / f"{family}_LAC{level}_make.log").write_text(out + out2)
            if code == 0 and code2 == 0:
                r.build_status = "pass"
            else:
                r.build_status = "fail"
                r.notes.append("make failed")
                results.append(r)
                continue

            code, out = run([str(build_dir / "lac"), "correctness"])
            (logs_dir / f"{family}_LAC{level}_correctness.log").write_text(out)
            if code == 0 and "error block:0" in out:
                r.kat_status = "pass"
            else:
                r.kat_status = "fail"
                r.notes.append("correctness harness reported failure or unexpected output")

            object_paths = [str(build_dir / obj) for obj in OBJECTS if (build_dir / obj).exists()]
            bench_exe = build_dir / "bench_lac_baseline"
            cmd = [
                "gcc", "-O3", "-Wall", "-mavx2", "-maes", "-DNDEBUG",
                f"-DBENCH_ITERATIONS={args.iterations}", "-I", str(build_dir),
                str(BENCH_C), *object_paths, "-lcrypto",
            ]
            if family == "v3a":
                cmd.append("-lm")
            cmd.extend(["-o", str(bench_exe)])
            code, out = run(cmd)
            if code != 0:
                (logs_dir / f"{family}_LAC{level}_bench_build.log").write_text(out)
                r.notes.append("standalone benchmark build failed")
                results.append(r)
                continue
            code, out = run([str(bench_exe)])
            (logs_dir / f"{family}_LAC{level}_bench.log").write_text(out)
            if code == 0:
                r.values = parse_key_values(out)
                r.iterations = int(r.values.get("ITERATIONS", "0"))
            else:
                r.notes.append("standalone benchmark run failed")
            results.append(r)

    env_after = collect_env()
    md = make_markdown(results, env_before, env_after, args.impl)
    (results_dir / "baseline_report.md").write_text(md)
    with (results_dir / "baseline_results.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Family", "Level", "q", "pk_bytes", "ct_bytes", "sk_bytes", "ss_bytes", "build_status", "kat_status", "iterations", "KG_kCycles", "Enc_kCycles", "Dec_kCycles", "notes"])
        for r in results:
            v = r.values
            writer.writerow([r.family, r.level, r.q, v.get("CRYPTO_PUBLICKEYBYTES", ""), v.get("CRYPTO_CIPHERTEXTBYTES", ""), v.get("CRYPTO_SECRETKEYBYTES", ""), v.get("CRYPTO_BYTES", ""), r.build_status, r.kat_status, r.iterations, v.get("KG_KCYCLES_MEDIAN", ""), v.get("ENC_KCYCLES_MEDIAN", ""), v.get("DEC_KCYCLES_MEDIAN", ""), "; ".join(r.notes)])
    print(md)
    return 0 if all(r.build_status == "pass" and r.kat_status == "pass" and r.values for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())

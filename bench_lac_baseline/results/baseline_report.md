# LAC baseline benchmark results

These measurements use the original LAC implementation sources copied into a temporary build tree. Only the copied `lac_param.h` security-level selector is changed per target so the six requested parameter sets can be built; no cryptographic implementation source in the repository is modified.

## Environment
- CPU model: Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz
- OS: Linux 8e51ac93822e 6.12.47 #1 SMP Mon Oct 27 10:01:15 UTC 2025 x86_64 x86_64 x86_64 GNU/Linux
- Compiler: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- Branch: work
- Commit: ba77f49fb3d0f4668088e061216ac2b43c308990
- Working tree before task: clean (verified with `git status --short` before adding `bench_lac_baseline/`)
- Working tree after benchmark run, before committing these benchmark artifacts: `?? bench_lac_baseline/`
- Implementation directory choice: `avx` (AVX2/intel64 performance path)
- Repository Makefile build flags: `-O3 -Wall -mavx2 -maes -DNDEBUG`
- Standalone benchmark build flags: `-O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=<iterations>` plus `-lcrypto` and, for v3a, `-lm` to match its AVX Makefile

## Target directories
- LAC-128-v3a: `LAC-v3a/avx`; build copy `bench_lac_baseline/results/build/v3a_LAC128_avx`
- LAC-192-v3a: `LAC-v3a/avx`; build copy `bench_lac_baseline/results/build/v3a_LAC192_avx`
- LAC-256-v3a: `LAC-v3a/avx`; build copy `bench_lac_baseline/results/build/v3a_LAC256_avx`
- LAC-128-v3b: `LAC-v3b/avx`; build copy `bench_lac_baseline/results/build/v3b_LAC128_avx`
- LAC-192-v3b: `LAC-v3b/avx`; build copy `bench_lac_baseline/results/build/v3b_LAC192_avx`
- LAC-256-v3b: `LAC-v3b/avx`; build copy `bench_lac_baseline/results/build/v3b_LAC256_avx`

## Results
| Family | Level | q | pk_bytes | ct_bytes | sk_bytes | ss_bytes | build_status | kat_status | iterations | KG_kCycles | Enc_kCycles | Dec_kCycles | notes |
|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|
| v3a | 128 | 251 | 544 | 704 | 1056 | 16 | pass | pass | 1000 | 21.020 | 36.348 | 49.325 | none |
| v3a | 192 | 251 | 1056 | 1352 | 1568 | 32 | pass | pass | 1000 | 32.218 | 54.159 | 77.090 | none |
| v3a | 256 | 251 | 1056 | 1464 | 1824 | 32 | pass | pass | 1000 | 45.041 | 81.786 | 139.992 | none |
| v3b | 128 | 256 | 544 | 704 | 1056 | 16 | pass | pass | 1000 | 14.494 | 25.817 | 33.152 | none |
| v3b | 192 | 256 | 1056 | 1352 | 1568 | 32 | pass | pass | 1000 | 18.905 | 33.638 | 48.008 | none |
| v3b | 256 | 256 | 1056 | 1464 | 1824 | 32 | pass | pass | 1000 | 26.738 | 50.067 | 92.647 | none |

## Commands
### v3a LAC-128
- Build: `make -C bench_lac_baseline/results/build/v3a_LAC128_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC128_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3a_LAC128_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3a_LAC128_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -lm -o bench_lac_baseline/results/build/v3a_LAC128_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3a_LAC128_avx/bench_lac_baseline`
### v3a LAC-192
- Build: `make -C bench_lac_baseline/results/build/v3a_LAC192_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC192_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3a_LAC192_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3a_LAC192_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -lm -o bench_lac_baseline/results/build/v3a_LAC192_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3a_LAC192_avx/bench_lac_baseline`
### v3a LAC-256
- Build: `make -C bench_lac_baseline/results/build/v3a_LAC256_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC256_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3a_LAC256_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3a_LAC256_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -lm -o bench_lac_baseline/results/build/v3a_LAC256_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3a_LAC256_avx/bench_lac_baseline`
### v3b LAC-128
- Build: `make -C bench_lac_baseline/results/build/v3b_LAC128_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC128_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3b_LAC128_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3b_LAC128_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -o bench_lac_baseline/results/build/v3b_LAC128_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3b_LAC128_avx/bench_lac_baseline`
### v3b LAC-192
- Build: `make -C bench_lac_baseline/results/build/v3b_LAC192_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC192_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3b_LAC192_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3b_LAC192_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -o bench_lac_baseline/results/build/v3b_LAC192_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3b_LAC192_avx/bench_lac_baseline`
### v3b LAC-256
- Build: `make -C bench_lac_baseline/results/build/v3b_LAC256_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC256_avx`
- Correctness/KAT: `bench_lac_baseline/results/build/v3b_LAC256_avx/lac correctness`
- Benchmark: `gcc -O3 -Wall -mavx2 -maes -DNDEBUG -DBENCH_ITERATIONS=1000 -I bench_lac_baseline/results/build/v3b_LAC256_avx bench_lac_baseline/bench_lac_baseline.c <original objects> -lcrypto -o bench_lac_baseline/results/build/v3b_LAC256_avx/bench_lac_baseline && bench_lac_baseline/results/build/v3b_LAC256_avx/bench_lac_baseline`

## Comparison summary
- Both v3a and v3b compile and pass the repository correctness harness for LAC-128, LAC-192, and LAC-256 on this machine.
- LAC-128: by summed median KEM operation cycles, v3b is faster on this run (v3a 106.693 kCycles vs v3b 73.463 kCycles).
- LAC-192: by summed median KEM operation cycles, v3b is faster on this run (v3a 163.467 kCycles vs v3b 100.551 kCycles).
- LAC-256: by summed median KEM operation cycles, v3b is faster on this run (v3a 266.819 kCycles vs v3b 169.452 kCycles).
- Use the matching original family as the baseline for any later optimization: v3a/q=251 for v3a comparisons and v3b/q=256 for v3b comparisons. Do not mix the two families.
- Reproducibility issues: cycle counts were collected inside the current OS/VM environment with no CPU pinning or frequency control by this script. They are suitable as a local baseline, but paper-quality Viper comparisons should rerun under a pinned, isolated, frequency-controlled setup and report variance across repeated runs.
- No TCHES2021 NTT-unfriendly multiplication optimization was imported, implemented, or tested in this baseline run.

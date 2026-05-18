# LAC all-implementation benchmark summary

## Important classification correction
The previous `bench_lac_baseline/run_baseline.py` defaulted to the `avx` implementation directory. Those previous fast numbers therefore came from the optimized AVX2/intel64 path, not from scalar reference code, and they must not be cited as reference numbers.

## Environment and provenance
- CPU model: Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz
- OS and version: Linux 8e51ac93822e 6.12.47 #1 SMP Mon Oct 27 10:01:15 UTC 2025 x86_64 x86_64 x86_64 GNU/Linux
- Compiler: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0
- Branch: work
- Commit: a6023070b027d2592751e8f0eda32f3521ab28c5
- Git status before script run: `dirty`
- Git status after script run: `dirty`
- Exact command used: `bash scripts/bench_lac_all.sh`
- Iterations: 1000
- Timing method: standalone `bench_lac_baseline/bench_lac_baseline.c`, `RDTSCP` per-operation cycle samples, median reported in kCycles.
- Size mapping: `CRYPTO_PUBLICKEYBYTES`, `CRYPTO_CIPHERTEXTBYTES`, `CRYPTO_SECRETKEYBYTES`, and `CRYPTO_BYTES` are read from each copied build's `api.h`/`lac_param.h` through the compiled benchmark.

## Directory audit
### v3a source directories
- `LAC-v3a/avx`: avx2_or_optimized; cflags `-O3 -Wall -mavx2 -maes -DNDEBUG`; reasons: flags -mavx2,-maes; source aes256ctr.c:immintrin.h,bin-lwe.c:immintrin.h,aes256ctr.h:immintrin.h; directory name avx
- `LAC-v3a/opt`: avx2_or_optimized; cflags `-O3 -Wall -DNDEBUG`; reasons: directory name opt
- `LAC-v3a/ref`: reference; cflags `-O3 -Wall -DNDEBUG`; reasons: scalar ref directory; no AVX2/intel64 flags or intrinsics detected
### v3b source directories
- `LAC-v3b/avx`: avx2_or_optimized; cflags `-O3 -Wall -mavx2 -maes -DNDEBUG`; reasons: flags -mavx2,-maes; source aes256ctr.c:immintrin.h,bin-lwe.c:immintrin.h,aes256ctr.h:immintrin.h; directory name avx
- `LAC-v3b/opt`: avx2_or_optimized; cflags `-O3 -Wall -DNDEBUG`; reasons: directory name opt
- `LAC-v3b/ref`: reference; cflags `-O3 -Wall -DNDEBUG`; reasons: scalar ref directory; no AVX2/intel64 flags or intrinsics detected

### Detected reference directories
- `LAC-v3a/ref`
- `LAC-v3b/ref`

### Detected AVX2 or optimized directories
- `LAC-v3a/avx` (flags -mavx2,-maes; source aes256ctr.c:immintrin.h,bin-lwe.c:immintrin.h,aes256ctr.h:immintrin.h; directory name avx)
- `LAC-v3a/opt` (directory name opt)
- `LAC-v3b/avx` (flags -mavx2,-maes; source aes256ctr.c:immintrin.h,bin-lwe.c:immintrin.h,aes256ctr.h:immintrin.h; directory name avx)
- `LAC-v3b/opt` (directory name opt)

### Selected benchmark directories
- v3a reference: `LAC-v3a/ref`
- v3a avx2: `LAC-v3a/avx`
- v3b reference: `LAC-v3b/ref`
- v3b avx2: `LAC-v3b/avx`

## Unavailable targets
- none

## Build commands and flags actually used
- v3a LAC-128 reference: source `LAC-v3a/ref`; build `make -C bench_lac_baseline/results/build/v3a_LAC128_reference_ref clean && make -C bench_lac_baseline/results/build/v3a_LAC128_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3a LAC-192 reference: source `LAC-v3a/ref`; build `make -C bench_lac_baseline/results/build/v3a_LAC192_reference_ref clean && make -C bench_lac_baseline/results/build/v3a_LAC192_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3a LAC-256 reference: source `LAC-v3a/ref`; build `make -C bench_lac_baseline/results/build/v3a_LAC256_reference_ref clean && make -C bench_lac_baseline/results/build/v3a_LAC256_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3a LAC-128 avx2: source `LAC-v3a/avx`; build `make -C bench_lac_baseline/results/build/v3a_LAC128_avx2_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC128_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`
- v3a LAC-192 avx2: source `LAC-v3a/avx`; build `make -C bench_lac_baseline/results/build/v3a_LAC192_avx2_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC192_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`
- v3a LAC-256 avx2: source `LAC-v3a/avx`; build `make -C bench_lac_baseline/results/build/v3a_LAC256_avx2_avx clean && make -C bench_lac_baseline/results/build/v3a_LAC256_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`
- v3b LAC-128 reference: source `LAC-v3b/ref`; build `make -C bench_lac_baseline/results/build/v3b_LAC128_reference_ref clean && make -C bench_lac_baseline/results/build/v3b_LAC128_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3b LAC-192 reference: source `LAC-v3b/ref`; build `make -C bench_lac_baseline/results/build/v3b_LAC192_reference_ref clean && make -C bench_lac_baseline/results/build/v3b_LAC192_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3b LAC-256 reference: source `LAC-v3b/ref`; build `make -C bench_lac_baseline/results/build/v3b_LAC256_reference_ref clean && make -C bench_lac_baseline/results/build/v3b_LAC256_reference_ref`; flags `-O3 -Wall -DNDEBUG`
- v3b LAC-128 avx2: source `LAC-v3b/avx`; build `make -C bench_lac_baseline/results/build/v3b_LAC128_avx2_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC128_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`
- v3b LAC-192 avx2: source `LAC-v3b/avx`; build `make -C bench_lac_baseline/results/build/v3b_LAC192_avx2_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC192_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`
- v3b LAC-256 avx2: source `LAC-v3b/avx`; build `make -C bench_lac_baseline/results/build/v3b_LAC256_avx2_avx clean && make -C bench_lac_baseline/results/build/v3b_LAC256_avx2_avx`; flags `-O3 -Wall -mavx2 -maes -DNDEBUG`

## Results
| Family | Level | q | implementation | build_status | kat_status | correctness_status | iterations | KG_kCycles | Enc_kCycles | Dec_kCycles | source_dir | notes |
|---|---:|---:|---|---|---|---|---:|---:|---:|---:|---|---|
| v3a | 128 | 251 | reference | pass | pass | pass | 1000 | 61.674 | 100.260 | 131.040 | LAC-v3a/ref | none |
| v3a | 192 | 251 | reference | pass | pass | pass | 1000 | 103.574 | 164.859 | 220.609 | LAC-v3a/ref | none |
| v3a | 256 | 251 | reference | pass | pass | pass | 1000 | 137.396 | 242.215 | 362.667 | LAC-v3a/ref | none |
| v3a | 128 | 251 | avx2 | pass | pass | pass | 1000 | 28.214 | 49.850 | 49.123 | LAC-v3a/avx | none |
| v3a | 192 | 251 | avx2 | pass | pass | pass | 1000 | 32.253 | 54.271 | 76.484 | LAC-v3a/avx | none |
| v3a | 256 | 251 | avx2 | pass | pass | pass | 1000 | 45.032 | 81.847 | 139.923 | LAC-v3a/avx | none |
| v3b | 128 | 256 | reference | pass | pass | pass | 1000 | 57.535 | 95.879 | 124.832 | LAC-v3b/ref | none |
| v3b | 192 | 256 | reference | pass | pass | pass | 1000 | 97.350 | 157.315 | 208.426 | LAC-v3b/ref | none |
| v3b | 256 | 256 | reference | pass | pass | pass | 1000 | 139.985 | 244.417 | 365.961 | LAC-v3b/ref | none |
| v3b | 128 | 256 | avx2 | pass | pass | pass | 1000 | 14.432 | 25.990 | 33.499 | LAC-v3b/avx | none |
| v3b | 192 | 256 | avx2 | pass | pass | pass | 1000 | 18.850 | 34.339 | 47.838 | LAC-v3b/avx | none |
| v3b | 256 | 256 | avx2 | pass | pass | pass | 1000 | 26.821 | 50.336 | 91.916 | LAC-v3b/avx | none |

## Suitability for Viper paper
These rows include family, level, implementation class, source directory, build command, compiler flags, commit, timing method, and correctness status. They are useful as a local baseline, but should not be treated as paper-ready until rerun on the final evaluation machine with CPU pinning, fixed frequency/turbo policy, isolated cores, repeated trials, and a documented noise/variance analysis.

## Reproducibility caveats
- Hypervisor vendor reported by `lscpu`: KVM.
- This script does not pin CPU affinity, disable turbo boost, set a fixed CPU frequency, isolate the host/VM, or measure cross-run variance.
- No TCHES2021 NTT-unfriendly multiplication optimization was imported, implemented, or tested.

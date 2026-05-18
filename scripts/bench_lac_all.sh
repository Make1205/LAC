#!/usr/bin/env bash
set -euo pipefail

if [[ ! -d "bench_lac_baseline" || ! -d "LAC-v3a" || ! -d "LAC-v3b" ]]; then
  echo "error: run this script from the repository root" >&2
  exit 1
fi

if [[ -z "${ITERS+x}" ]]; then
  ITERS=1000
  LAC_BENCH_COMMAND="bash scripts/bench_lac_all.sh"
else
  LAC_BENCH_COMMAND="ITERS=${ITERS} bash scripts/bench_lac_all.sh"
fi
export ITERS LAC_BENCH_COMMAND
python3 bench_lac_baseline/bench_lac_all.py

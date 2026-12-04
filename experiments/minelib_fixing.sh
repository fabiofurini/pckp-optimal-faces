#!/bin/bash
# Every run of the MineLib fixing experiment: the cases of minelib_cases.tsv,
# seeds 1-3, variants base / fix_heur / fix_adv, one Gurobi thread each,
# JOBS runs at a time (default 8), 1800 s time limit, 2700 s wall-clock guard.
# One JSON line per run is appended to experiments/results/minelib_fixing.jsonl;
# a run that dies (e.g. out of memory while building the model) leaves a
# line with status proc_fail:<exit code>.
#
#   bash experiments/minelib_fixing.sh            (from the repository root)
set -u
cd "$(dirname "$(readlink -f "$0")")/.."
OUT=${OUT:-experiments/results/minelib_fixing.jsonl}
JOBS=${JOBS:-8}
run() {
  IFS=$'\t' read -r name cap lb seed v <<< "$1"
  timeout 2700 python experiments/minelib_fixing.py "$name" "$cap" "$seed" "$v" --lb-adv "$lb" \
    || echo "{\"name\": \"$name\", \"cap_label\": \"$cap\", \"seed\": $seed, \"variant_req\": \"$v\", \"status\": \"proc_fail:$?\"}"
}
export -f run
grep -v '^#' experiments/minelib_cases.tsv | while IFS=$'\t' read -r name cap lb kind; do
  for seed in 1 2 3; do for v in base fix_heur fix_adv; do
    printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$cap" "$lb" "$seed" "$v"
  done; done
done | sort -t$'\t' -k4,4n -s | xargs -d '\n' -P "$JOBS" -I{} bash -c 'run "$@"' _ {} >> "$OUT"

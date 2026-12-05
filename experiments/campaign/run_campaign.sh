#!/usr/bin/env bash
# Driver of the final fixing campaign (see config.json).
#   phase 1: BASE, RC-H, BEST-H x 50 cases (cases.tsv) x 3 seeds
#   certify: results/strong_lb.tsv from the phase-1 incumbents (exact arithmetic)
#   phase 2: RC-S, BEST-S x 50 cases x 3 seeds
# Resumable: a run already in results/runs.jsonl, or marked in results/running/ as started by
# an earlier driver, is skipped.  At most JOBS runs at once,
# one thread each; a run starts only when MemAvailable >= MIN_FREE_GB and, on mclaughlin_limit
# (3 million arcs), when fewer than BIG_JOBS of its runs are running; a deferred run is taken
# up by the next pass.  A phase ends when all its runs are in runs.jsonl.
#   PYTHON=python bash experiments/campaign/run_campaign.sh [phase1|certify|phase2|all]
# Results go to experiments/campaign/results, or to $CAMPAIGN_RESULTS if it is set (a rerun
# should use a separate directory, so that the published results are never touched).
set -u
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"
PYTHON=${PYTHON:-python}
JOBS=${JOBS:-6}
MIN_FREE_GB=${MIN_FREE_GB:-8}
BIG_JOBS=${BIG_JOBS:-3}
RES="${CAMPAIGN_RESULTS:-$HERE/results}"
export CAMPAIGN_RESULTS="$RES"
OUT="$RES/runs.jsonl"
mkdir -p "$RES/solutions" "$RES/running"
touch "$OUT"
export PYTHON MIN_FREE_GB BIG_JOBS RES OUT HERE

memlog() {
  while true; do
    printf '%s %s\n' "$(date +%FT%T)" "$(awk '/MemAvailable|SwapTotal|SwapFree/ {printf "%s %d ", $1, $2/1024}' /proc/meminfo)" >> "$RES/memory.log"
    sleep 30
  done
}

run1() {
  IFS=$'\t' read -r name cap cfg seed <<< "$1"
  if grep -q "\"instance\": \"$name\", \"cap\": \"$cap\", [^}]*\"config\": \"$cfg\", \"seed\": $seed," "$OUT"; then
    return 0
  fi
  mark="$RES/running/${name}_${cap}_${cfg}_${seed}"
  if [ -e "$mark" ]; then          # started by an earlier driver, still running
    return 0
  fi
  # start only with MIN_FREE_GB available and, for the largest instance, fewer than BIG_JOBS of
  # its runs at once; otherwise defer the run to the next pass (see phase)
  export MARK="$mark" BIG=$([ "$name" = mclaughlin_limit ] && echo 1 || echo 0)
  ok=$(flock "$RES/running.lock" bash -c '
    n=$(ls "$RES/running" | grep -c "^mclaughlin_limit_")
    free=$(awk "/MemAvailable/ {print int(\$2/1048576)}" /proc/meminfo)
    if [ "$free" -ge "$MIN_FREE_GB" ] && { [ "$BIG" = 0 ] || [ "$n" -lt "$BIG_JOBS" ]; }; then
      touch "$MARK"; echo yes
    fi')
  if [ "$ok" != yes ]; then
    sleep 5
    return 0
  fi
  tmp=$(mktemp)
  if timeout 2700 "$PYTHON" "$HERE/run.py" "$name" "$cap" "$cfg" "$seed" \
      --strong "$RES/strong_lb.tsv" --solutions "$RES/solutions" > "$tmp" 2>> "$RES/runs.err" && [ -s "$tmp" ]; then
    :
  else
    code=$?
    echo "{\"instance\": \"$name\", \"cap\": \"$cap\", \"config\": \"$cfg\", \"seed\": $seed, \"status\": \"proc_fail:$code\"}" > "$tmp"
  fi
  flock "$OUT" -c "cat '$tmp' >> '$OUT'"
  rm -f "$tmp" "$mark"
}
export -f run1

todo() {        # runs of the phase not yet in OUT (including those still running)
  local cfgs="$1"
  grep -v '^#' "$HERE/cases.tsv" | while IFS=$'\t' read -r name cap rest; do
    for seed in 1 2 3; do for cfg in $cfgs; do
      grep -q "\"instance\": \"$name\", \"cap\": \"$cap\", [^}]*\"config\": \"$cfg\", \"seed\": $seed," "$OUT" \
        || printf '%s\t%s\t%s\t%s\n' "$name" "$cap" "$cfg" "$seed"
    done; done
  done | sort -t$'\t' -k4,4n -s
}

phase() {      # passes until every run of the phase is in OUT
  local cfgs="$1" list
  while true; do
    for f in "$RES"/running/*; do        # markers of runs that have finished
      [ -e "$f" ] || continue
      k=$(basename "$f"); seed=${k##*_}; r=${k%_*}; cfg=${r##*_}; r=${r%_*}; cap=${r##*_}; name=${r%_*}
      grep -q "\"instance\": \"$name\", \"cap\": \"$cap\", [^}]*\"config\": \"$cfg\", \"seed\": $seed," "$OUT" && rm -f "$f"
    done
    list=$(todo "$cfgs")
    [ -z "$list" ] && break
    printf '%s\n' "$list" | xargs -d '\n' -P "$JOBS" -I{} bash -c 'run1 "$@"' _ {}
    sleep 30
  done
}

memlog & MEMLOG=$!
trap 'kill $MEMLOG 2>/dev/null' EXIT
what=${1:-all}
if [ "$what" = phase1 ] || [ "$what" = all ]; then phase "BASE RC-H BEST-H"; fi
if [ "$what" = certify ] || [ "$what" = all ]; then
  "$PYTHON" "$HERE/certify_incumbents.py" > "$RES/strong_lb.tsv.tmp" && mv "$RES/strong_lb.tsv.tmp" "$RES/strong_lb.tsv"
fi
if [ "$what" = phase2 ] || [ "$what" = all ]; then phase "RC-S BEST-S"; fi

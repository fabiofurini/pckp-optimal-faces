"""Aggregation rules of the MineLib fixing experiment, in one place.

Used by minelib_fixing_table.py (tables and macros of the paper),
minelib_fixing_summary.py (plain-text summary) and make_figures.py.

Outcome of a run (one instance, capacity, variant and seed):
  * ``solved``  Gurobi proves optimality (status ``optimal``);
  * ``TL``      Gurobi stops at its 1800 s time limit (status ``time_limit``);
  * ``ML``      the process stops because Gurobi raises "Out of memory" (6 GB
                limit).  The JSONL then has a record without results
                (``proc_fail:1``).  A failure counts as ML only if the error log
                ``minelib_fixing.err`` holds as many "Out of memory" errors as
                there are failures and no other error; otherwise every failure
                counts as an unexpected failure (``F``);
  * ``missing`` no record at all for the run (``load`` refuses an incomplete
                set when given the list of cases, and duplicates always).

Time of a run: the recorded total time, i.e. the reduced costs plus Gurobi.
For a TL run this is the time limit plus the reduced costs, at least 1800 s.
ML, F and missing runs have no time and are never given one.

Time of a case and variant: the median over the three seeds, the runs being
ordered by time with every unsolved run after every solved one (in the data,
no solved run takes more than 1800 s, so this is also the plain median of the
recorded times).  With three seeds the median is the second run: with three
solved runs the middle time; with two, the slower of the two; with one or
none, the median run is unsolved and its outcome (TL or ML) is reported.

Comparable cases: those where every run of every variant is solved or TL.
Shifted geometric mean, over the comparable cases, of the per-case median
times (TL runs at their recorded time): exp(mean(log(t + 10))) - 10.

Exit gap: Gurobi's relative gap at exit, |bound - incumbent| / |incumbent|,
recorded as ``final_gap``; defined only for TL runs with an incumbent.  Gap
statistics are medians over the TL runs, independently of the time statistics.
"""
from __future__ import annotations

import json
import math
import os
import statistics as st
from collections import defaultdict

VARS = ("base", "fix_heur", "fix_adv")
SEEDS = (1, 2, 3)
TIME_LIMIT = 1800.0
SHIFT = 10.0


def capkey(c):
    return -1.0 if c == "own" else float(c[1:])


def expected_cases(path):
    """(instance, capacity) pairs of minelib_cases.tsv."""
    out = []
    for line in open(path):
        if line.strip() and not line.startswith("#"):
            f = line.rstrip("\n").split("\t")
            out.append((f[0], f[1]))
    return out


def load(path, cases=None):
    """Runs keyed by (name, cap) -> variant -> seed -> record, and a summary of
    the failed processes: {'ML': n, 'F': n} with the evidence used.
    A second record for the same (instance, capacity, variant, seed) is an
    error.  With ``cases`` (a list of (instance, capacity)), every combination
    with VARS and SEEDS must be present and no other may be."""
    runs = defaultdict(lambda: defaultdict(dict))
    fails = []
    for n, line in enumerate(open(path), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        var = r["variant"] if "variant" in r else r["variant_req"]
        slot = runs[(r["name"], r["cap_label"])][var]
        if r["seed"] in slot:
            raise ValueError(f"{path}:{n}: duplicate record for {r['name']} {r['cap_label']} {var} seed {r['seed']}")
        slot[r["seed"]] = r
        if "variant" not in r:
            fails.append(r)
    if cases is not None:
        want = {(c, v, s) for c in cases for v in VARS for s in SEEDS}
        have = {(k, v, s) for k, vs in runs.items() for v, ss in vs.items() for s in ss}
        if want != have:
            raise ValueError(f"{path}: {len(want - have)} expected runs missing, {len(have - want)} unexpected: "
                             f"{sorted(want - have)[:5]} {sorted(have - want)[:5]}")
    err = os.path.splitext(path)[0] + ".err"
    oom = other = 0
    if os.path.exists(err):
        text = open(err).read()
        oom = text.count("GurobiError: Out of memory")
        other = text.count("Traceback (most recent call last)") - oom
    memory = bool(fails) and oom == len(fails) and other == 0
    for r in fails:
        r["outcome"] = "ML" if memory else "F"
    return runs, {"failed": len(fails), "oom_in_log": oom, "other_errors_in_log": other,
                  "ML": len(fails) if memory else 0, "F": 0 if memory else len(fails)}


def outcome(r):
    """solved, TL, ML, F or missing."""
    if r is None:
        return "missing"
    if "variant" not in r:
        return r["outcome"]
    if r["status"] == "optimal":
        return "solved"
    if r["status"] == "time_limit":
        return "TL"
    raise ValueError(f"unknown status {r['status']!r}")


def run_time(r):
    return r["total_s"] if outcome(r) in ("solved", "TL") else None


def gap(r):
    """exit gap of a TL run, or None when undefined (no incumbent)."""
    if outcome(r) != "TL" or r.get("incumbent") is None or r.get("final_gap") is None:
        return None
    g = r["final_gap"]
    return None if (g is None or not math.isfinite(g)) else g


def seed_runs(v, var):
    return [v.get(var, {}).get(s) for s in SEEDS]


def counts(rs):
    c = {"solved": 0, "TL": 0, "ML": 0, "F": 0, "missing": 0}
    for r in rs:
        c[outcome(r)] += 1
    return c


def median_run(rs):
    """the median run of three seeds, solved runs first by time, then TL, then
    the runs without results; None if the median run has no record."""
    order = {"solved": 0, "TL": 1, "ML": 2, "F": 2, "missing": 3}
    srt = sorted(rs, key=lambda r: (order[outcome(r)], run_time(r) or 0.0))
    return srt[len(srt) // 2]


def median_time(rs):
    """(outcome of the median run, median time if all runs have a time else None)."""
    m = median_run(rs)
    o = outcome(m)
    if o == "solved":
        return "solved", m["total_s"]
    return o, (st.median(run_time(r) for r in rs) if all(run_time(r) is not None for r in rs) else None)


def comparable(runs):
    return [k for k in sorted(runs, key=lambda k: (k[0], capkey(k[1])))
            if all(outcome(r) in ("solved", "TL") for var in VARS for r in seed_runs(runs[k], var))]


def sgm(xs):
    return math.exp(sum(math.log(x + SHIFT) for x in xs) / len(xs)) - SHIFT


def fixed_share(v, var):
    """median share of the items fixed (fixing is deterministic: equal on all seeds)."""
    xs = [r["fixed_share"] for r in seed_runs(v, var) if r is not None and "fixed_share" in r]
    return st.median(xs) if xs else None

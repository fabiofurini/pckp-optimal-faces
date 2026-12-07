"""Aggregation rules of the final fixing campaign, in one place (tables, summary, checks).

Outcome of a run (case = instance and capacity, configuration, seed):
  * ``solved``  Gurobi proves optimality within the end-to-end budget;
  * ``TL``      the budget (1800 s, preprocessing included) runs out;
  * ``ML``      Gurobi stops for lack of memory (6 GB);
  * ``F``       any other failure (none expected; reported, never hidden).

Reconstructed runs.  A configuration whose fixing set is empty has the model of BASE;
it is not solved again (``status: derived``).  Its outcome is reconstructed from the BASE
run of the same seed, shifted by its own preprocessing time P: if BASE was solved at time
T and P + T <= budget, solved at P + T; if BASE ran out of memory at T and P + T <= budget,
ML; otherwise TL, with the incumbent and bound that BASE held at time budget - P (read on
its recorded trajectory).  Reconstructed runs carry ``reconstructed: True``.

Time of a run (for the aggregation): its end-to-end time (preprocessing + model + Gurobi)
if solved.  TL and ML runs are both "unsolved" and get a conventional penalty of BUDGET
seconds, which is not the time they actually consumed (an ML run stops earlier); F runs
(none expected) are treated the same way and counted apart.  The raw results and the
detailed tables keep TL, ML and F distinct; the summary tables do not.
Per case and configuration: the median run over the three seeds, unsolved runs after
solved ones.  Shifted geometric mean (shift 10 s) of these medians over the cases of the
summary.  Speedup of a configuration: SGM(BASE) / SGM(configuration).
"Solved runs not solved by BASE": runs that the configuration solves while the BASE run of
the same case and seed is unsolved (TL or ML).
"Cases at least twice as fast": cases with (median BASE time + 10) / (median time + 10) >= 2,
penalties included (with BASE unsolved the ratio is a lower bound).
Largest speedup: max over the pairs (case, seed) solved by both BASE and the configuration of
BASE time / configuration time -- only actual times, no penalty.

Tables of the paper.  All cases are run; the tables of the paper report the instances with
more than MIN_N items (decision of the authors, 2026-12-04, before any run of the two smaller
instances, zuck_small and newman1); the others are in the tables of the replication package.

Easy cases.  A case is easy if BASE solves it with every seed within EASY seconds: there
fixing cannot matter.  The rule looks at BASE only and was fixed before the results of
the fixing configurations were examined.  Easy cases stay in the raw results and in the
case-by-case and run-by-run tables; the summary of the paper is over the other cases.

Change of the aggregation rule (2026-12-04, after the first runs).  The protocol first
left out of the summary every case with a run at the memory limit and computed the mean
time only over the cases without ML or F runs.  After the first results (BASE at the
memory limit on mclaughlin_limit f0.1, solved with fixing) the authors replaced it with
the rule above, uniform over the configurations: no case is excluded because of its
computational outcome (other than the easy rule, which concerns BASE only and was fixed
in advance), and every unsolved run is penalized at BUDGET.  Protocol and instance
selection are unchanged.
"""
from __future__ import annotations

import json
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIGS = ("BASE", "RC-H", "BEST-H", "RC-S", "BEST-S")
SEEDS = (1, 2, 3)
BUDGET = 1800.0
SHIFT = 10.0
MIN_N = 10000               # the tables of the paper report the instances with more than MIN_N items
EASY = 10.0                 # "a few seconds" (decision of the authors, 2026-12-04)


def cases(path=os.path.join(HERE, "cases.tsv")):
    out = []
    for line in open(path):
        if line.strip() and not line.startswith("#"):
            f = line.rstrip("\n").split("\t")
            out.append(dict(instance=f[0], cap=f[1], c=float(f[2]), alpha=float(f[3]), n=int(f[4]), m=int(f[5]),
                            kind=f[6]))
    return out


def outcome_of(status):
    return {"optimal": "solved", "time_limit": "TL", "mem_limit": "ML"}.get(status, "F")


def _at(traj, t):
    """(incumbent, bound) held at end-to-end time t on a BASE trajectory."""
    inc = bnd = None
    for (tt, b, d) in traj:
        if tt > t:
            break
        inc = b if b > -1e99 else None
        bnd = d if d < 1e99 else None
    return inc, bnd


def reconstruct(r, base):
    """The outcome of the derived run r from the BASE run of the same seed."""
    P = r["prep_s"]
    out = dict(r, reconstructed=True, base_status=base["status"])
    T = base.get("total_s", 0.0)
    st_ = outcome_of(base["status"])
    if st_ in ("solved", "ML") and P + T <= BUDGET:
        out.update(outcome=st_, time=P + T if st_ == "solved" else BUDGET,
                   obj=base.get("obj"), bound=base.get("bound"))
    elif st_ == "F":
        out.update(outcome="F", time=BUDGET, obj=None, bound=None)
    else:
        inc, bnd = _at(base.get("traj", []), BUDGET - P)
        out.update(outcome="TL", time=BUDGET, obj=inc, bound=bnd)
    if out.get("obj") is not None and out.get("bound") is not None:
        out["gap"] = abs(out["bound"] - out["obj"]) / max(abs(out["obj"]), 1e-12)
    return out


def load(path=os.path.join(HERE, "results", "runs.jsonl"), check=True):
    """Runs keyed by (instance, cap, config, seed), derived runs reconstructed.  With check,
    refuses duplicates and an incomplete set."""
    raw = {}
    for line in open(path):
        r = json.loads(line)
        k = (r["instance"], r["cap"], r["config"], r["seed"])
        if k in raw:
            raise ValueError(f"duplicate run {k}")
        raw[k] = r
    out = {}
    for k, r in raw.items():
        if r.get("status") == "derived":
            base = raw.get((k[0], k[1], "BASE", k[3]))
            if base is None and not check:
                continue                    # provisional tables: BASE still running
            if base is None:
                raise ValueError(f"derived run {k} without its BASE run")
            out[k] = reconstruct(r, base)
        else:
            s = r.get("status", "")
            o = outcome_of(s)
            t = r.get("total_s")
            out[k] = dict(r, reconstructed=False, outcome=o,
                          time=(min(t, BUDGET) if o == "solved" else BUDGET),
                          gap=r.get("final_gap") if o == "TL" else (0.0 if o == "solved" else None))
    if check:
        want = {(c["instance"], c["cap"], g, s) for c in cases() for g in CONFIGS for s in SEEDS}
        missing = want - set(out)
        if missing:
            raise ValueError(f"{len(missing)} runs missing, e.g. {sorted(missing)[:3]}")
    return out


def easy(runs, c):
    return all(runs[(c["instance"], c["cap"], "BASE", s)]["outcome"] == "solved"
               and runs[(c["instance"], c["cap"], "BASE", s)]["time"] <= EASY for s in SEEDS)


def main_cases(runs, case_list):
    """The cases of the summary tables: those that are not easy."""
    return [c for c in case_list if not easy(runs, c)]


def median_run(runs):
    """The median of three runs, solved ones first by time, unsolved after."""
    key = sorted(runs, key=lambda r: (r["outcome"] != "solved", r["time"] if r["time"] is not None else math.inf))
    return key[len(key) // 2]


def sgm(times, shift=SHIFT):
    return math.exp(sum(math.log(t + shift) for t in times) / len(times)) - shift


def fixed_share(runs, c, g):
    r = runs[(c["instance"], c["cap"], g, 1)]
    if g == "BASE":
        return 0.0
    return 100.0 * (r.get("fixed0", 0) + r.get("fixed1", 0)) / r["n"]


def case_speedup(runs, c, g):
    """Median time of BASE over median time of g on case c (a TL run counts at the budget,
    so with BASE at the time limit the ratio is a lower bound)."""
    t = [median_run([runs[(c["instance"], c["cap"], h, s)] for s in SEEDS])["time"] for h in ("BASE", g)]
    return (t[0] + SHIFT) / (t[1] + SHIFT)


def summary(runs, case_list):
    """Per configuration: mean share fixed, mean preprocessing, solved runs, solved runs that
    BASE does not solve, SGM, speedup, cases at least twice as fast, largest speedup."""
    out = {}
    for g in CONFIGS:
        rs = [runs[(c["instance"], c["cap"], g, s)] for c in case_list for s in SEEDS]
        med = [median_run([runs[(c["instance"], c["cap"], g, s)] for s in SEEDS]) for c in case_list]
        pairs = [(runs[(c["instance"], c["cap"], "BASE", s)], runs[(c["instance"], c["cap"], g, s)])
                 for c in case_list for s in SEEDS]
        both = [b["time"] / r["time"] for b, r in pairs if b["outcome"] == r["outcome"] == "solved" and r["time"] > 0]
        out[g] = dict(
            fixed=st.mean(fixed_share(runs, c, g) for c in case_list),
            prep=st.mean(r.get("prep_s", 0.0) for r in rs),
            prep_max=max(r.get("prep_s", 0.0) for r in rs),
            solved=sum(r["outcome"] == "solved" for r in rs), runs=len(rs),
            rescued=sum(r["outcome"] == "solved" and b["outcome"] != "solved" for b, r in pairs),
            sgm=sgm([r["time"] for r in med]) if med else None,
            faster2=sum(case_speedup(runs, c, g) >= 2.0 for c in case_list),
            best_case=max(both) if both else None)
    for g in CONFIGS:
        out[g]["speedup"] = out["BASE"]["sgm"] / out[g]["sgm"] if out[g]["sgm"] else None
    return out

"""Strong LB of every case: the best incumbent of phase 1, certified in exact arithmetic.

Candidates: the final incumbent of every phase-1 run that Gurobi solved (BASE, RC-H,
BEST-H, three seeds; a fixed model is a restriction of the full one, so its solutions
are feasible for the full model) and the macroitem heuristic.  Each candidate is
rounded to 0/1 and checked exactly: x_i <= x_j on every arc, sum w_i x_i <= c, value
sum p_i x_i, all in rational arithmetic on the data as read (each float is the decimal it
represents).  The Strong LB is the largest certified value.

A stored value (minelib_cases.tsv of release v1.1.0, "proven" or "best_known") is used
only through a certified solution of the same value: the table reports whether one was
found.  The cost of the Strong LB is reported apart: the earliest end-to-end time at
which a phase-1 run held an incumbent of that value ("found_s"), and whether a phase-1
run proved it optimal.

    python experiments/campaign/certify_incumbents.py > results/strong_lb.tsv
"""
import json
import os
import sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(HERE))

PHASE1 = ("BASE", "RC-H", "BEST-H")


def certify(inst, x, c):
    """Exact value of the 0/1 vector x if it is feasible (closed, within capacity), else None."""
    from macroitems.fixing import exact_data
    p, w = exact_data(inst)
    a = inst.arcs
    if a.size and np.any(x[a[:, 0]] & ~x[a[:, 1]]):
        return None
    idx = np.flatnonzero(x).tolist()
    if sum((w[i] for i in idx), Fraction(0)) > Fraction(repr(float(c))):
        return None
    return sum((p[i] for i in idx), Fraction(0))


def main():
    from macroitems import canonical_path
    from macroitems.fixing import exact_canonical_path, exact_heuristic
    from minelib_screening import load
    res = os.environ.get("CAMPAIGN_RESULTS", os.path.join(HERE, "results"))
    runs = [json.loads(x) for x in open(os.path.join(res, "runs.jsonl"))]
    stored = {}
    for line in open(os.path.join(HERE, "stored_bounds.tsv")):
        if not line.startswith("#") and line.strip():
            f = line.rstrip("\n").split("\t")
            stored[(f[0], f[1])] = (f[2], f[3])
    minelib = os.path.join(ROOT, "instances_raw", "minelib")
    minelib = os.environ.get("MINELIB", minelib)
    print("# instance\tcapacity\tstrong LB (exact)\tstrong LB (float)\tsource\tfound_s\tproven\t"
          "candidates\tcertified\tstored value\tstored kind\tstored value certified")
    for line in open(os.path.join(HERE, "cases.tsv")):
        if line.startswith("#"):
            continue
        name, cap, c = line.rstrip("\n").split("\t")[:3]
        c = float(c)
        inst, scale, _ = load(os.path.join(minelib, name))
        path = exact_canonical_path(inst, canonical_path(inst))[0]
        heur, hmask = exact_heuristic(inst, path, c)
        assert certify(inst, hmask.astype(bool), c) == heur
        best, src, cand, ok = heur, "heuristic", 1, 1
        vals = []
        for r in runs:
            if (r["instance"], r["cap"]) != (name, cap) or r["config"] not in PHASE1 or not r.get("solution"):
                continue
            cand += 1
            x = np.unpackbits(np.load(os.path.join(res, "solutions", r["solution"])))[:inst.n].astype(bool)
            v = certify(inst, x, c)
            if v is None:
                continue
            ok += 1
            vals.append((v, r))
            if v > best:
                best, src = v, f"{r['config']} seed {r['seed']}"
        hits = [r for v, r in vals if v == best]
        found = min((r["best_found_s"] for r in hits if r.get("best_found_s") is not None), default=None)
        proven = any(r["status"] == "optimal" for r in hits)
        sv, sk = stored.get((name, cap), ("", ""))
        s_ok = ""
        if sv:
            target = Fraction(sv) * Fraction(scale)
            s_ok = "yes" if any(v == target for v, _ in vals) or heur == target else (
                "no (best certified is higher)" if best > target else "no")
        print(f"{name}\t{cap}\t{best}\t{float(best)!r}\t{src}\t{'' if found is None else round(found, 2)}\t"
              f"{'yes' if proven else 'no'}\t{cand}\t{ok}\t{sv}\t{sk}\t{s_ok}", flush=True)


if __name__ == "__main__":
    main()

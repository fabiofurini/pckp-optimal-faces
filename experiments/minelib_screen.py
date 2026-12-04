"""Screening of the MineLib instances (no Gurobi): for one instance, at the
library capacity and at the capacities floor(X * w(M_q)) for X in FRACS, the
LP value, the macroitem heuristic LB, and how many variables the strongest
reduced costs fix with that LB.  One JSON line per capacity.  The hard cases
of minelib_cases.tsv were chosen among these.

    for d in instances_raw/minelib/*/; do python experiments/minelib_screen.py "$d"; done \
        > experiments/results/minelib_screen.jsonl
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from macroitems import canonical_path, solution_from_path  # noqa: E402
from macroitems.stats import heuristic_integer  # noqa: E402
from minelib_common import TOL, load, strongest  # noqa: E402

FRACS = [0.05, 0.1, 0.25, 0.5, 0.75]


def main(stem):
    inst, scale, own = load(stem)
    t0 = time.perf_counter()
    path = canonical_path(inst)
    tpath = time.perf_counter() - t0
    Wq = float(path.W[path.q])
    caps = [("own", own)] if own else []
    caps += [(f"f{f}", float(np.floor(f * Wq))) for f in FRACS]
    for label, c in caps:
        row = dict(name=inst.name, n=inst.n, m=inst.m, k=path.k, q=path.q,
                   integral=bool(inst.is_integral()), scale=scale, cap_label=label, c=c,
                   c_over_Wq=round(c / Wq, 4) if Wq else None, path_s=round(tpath, 2))
        try:
            sol = solution_from_path(inst, path, c)
            if sol.degenerate:
                row["status"] = "degenerate:" + sol.degenerate
                print(json.dumps(row), flush=True)
                continue
            lb = heuristic_integer(inst, path, c)
            gap = sol.value - lb
            t1 = time.perf_counter()
            best, how = strongest(inst, sol)
            trc = time.perf_counter() - t1
            row["rc_mode"] = how
            b = np.nan_to_num(best, nan=-np.inf)
            f0 = int((sol.Z & (b > gap + TOL)).sum())
            f1 = int((sol.F & (b > gap + TOL)).sum())
            row.update(status="ok", z_lp=sol.value, lb=lb, gap=gap,
                       gap_rel=gap / abs(sol.value) if sol.value else None,
                       F=int(sol.F.sum()), H=int(sol.H.sum()), Z=int(sol.Z.sum()),
                       fixed0=f0, fixed1=f1, fixed_share=round((f0 + f1) / inst.n, 4),
                       rc_s=round(trc, 2))
        except Exception as e:  # noqa: BLE001
            row["status"] = f"error:{type(e).__name__}:{e}"
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])

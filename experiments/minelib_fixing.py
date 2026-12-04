"""Does strongest-reduced-cost fixing help Gurobi on hard MineLib instances?

One run per call; nothing is given to the solver beyond the model (no cutoff,
no start solution).  Variants:

* ``base``      the full integer model;
* ``fix_heur``  the variables fixed by the strongest reduced costs with
                LB = the macroitem heuristic (items of Z with s_i > z_LP - LB
                set to 0, items of F set to 1);
* ``fix_adv``   the same fixing with a strong LB that stands for an advanced
                heuristic: the optimum, or the best value found by the base
                runs (``--lb-adv``, in the units of the original data).

Fixing with s_i > z_LP - LB keeps every solution of value >= LB, hence an
optimal one.  The time of the reduced costs is part of ``total_s``.

The capacity is the library one (``own``) or ``fX`` = floor(X * w(M_q)),
where w(M_q) is the weight of the optimal closure without capacity.

Usage::

    python experiments/minelib_fixing.py kd f0.075 1 fix_heur
    python experiments/minelib_fixing.py kd f0.075 1 fix_adv --lb-adv 87698016.97351

Run every case with ``experiments/minelib_fixing.sh``.
"""
import argparse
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


def solve(inst, c, fix0, fix1, seed, time_limit, mem_limit_gb):
    import gurobipy as gp
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    m = gp.Model(env=env)
    m.Params.Threads = 1
    m.Params.Seed = seed
    m.Params.TimeLimit = time_limit
    m.Params.MIPGap = 0.0
    m.Params.MemLimit = mem_limit_gb
    m.Params.NodefileStart = 0.5
    lbv = np.zeros(inst.n)
    ubv = np.ones(inst.n)
    ubv[fix0] = 0.0
    lbv[fix1] = 1.0
    x = m.addMVar(inst.n, lb=lbv, ub=ubv, vtype=gp.GRB.BINARY)
    m.addConstr(inst.w @ x <= c)
    a = inst.arcs
    m.addConstr(x[a[:, 0]] <= x[a[:, 1]])
    m.setObjective(inst.p @ x, gp.GRB.MAXIMIZE)
    t0 = time.perf_counter()
    m.optimize()
    secs = time.perf_counter() - t0
    st = {gp.GRB.OPTIMAL: "optimal", gp.GRB.TIME_LIMIT: "time_limit", gp.GRB.MEM_LIMIT: "mem_limit",
          gp.GRB.INFEASIBLE: "infeasible"}.get(m.Status, str(m.Status))
    obj = float(m.ObjVal) if m.SolCount > 0 else None
    bound = float(m.ObjBound)
    out = dict(status=st, obj=obj, bound=bound, nodes=int(m.NodeCount), grb_s=round(secs, 2))
    m.dispose()
    env.dispose()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("instance", help="MineLib instance name, e.g. kd")
    ap.add_argument("cap_label", help="own, or fX for floor(X * w(M_q))")
    ap.add_argument("seed", type=int)
    ap.add_argument("variant", choices=["base", "fix_heur", "fix_adv"])
    ap.add_argument("--lb-adv", type=float, help="strong LB for fix_adv, original units")
    ap.add_argument("--time-limit", type=float, default=1800.0)
    ap.add_argument("--mem-limit-gb", type=float, default=6.0)
    ap.add_argument("--instances", default="instances_raw/minelib")
    a = ap.parse_args()

    inst, scale, own = load(os.path.join(a.instances, a.instance))
    path = canonical_path(inst)
    Wq = float(path.W[path.q])
    c = own if a.cap_label == "own" else float(np.floor(float(a.cap_label[1:]) * Wq))
    sol = solution_from_path(inst, path, c)
    lb_heur = heuristic_integer(inst, path, c)
    rc_s, how, lb = 0.0, "", None
    f0 = f1 = np.zeros(0, int)
    if a.variant != "base":
        if a.variant == "fix_heur":
            lb = lb_heur
        else:
            if a.lb_adv is None:
                ap.error("fix_adv needs --lb-adv")
            lb = a.lb_adv * scale
            lb -= 1e-9 * max(1.0, abs(lb))       # the value went through decimal text: stay below it
        assert sol.value - lb >= -1e-6 * max(1.0, abs(lb)), ("LB above the LP bound", sol.value, lb)
        t1 = time.perf_counter()
        best, how = strongest(inst, sol)
        rc_s = time.perf_counter() - t1
        b = np.nan_to_num(best, nan=-np.inf)
        gap = sol.value - lb
        f0 = np.flatnonzero(sol.Z & (b > gap + TOL))
        f1 = np.flatnonzero(sol.F & (b > gap + TOL))
    r = solve(inst, c, f0, f1, a.seed, a.time_limit, a.mem_limit_gb)
    obj = r["obj"]
    gap_exit = 0.0 if r["status"] == "optimal" else (
        (r["bound"] - obj) / max(1.0, abs(obj)) if obj is not None else None)
    print(json.dumps(dict(name=inst.name, n=inst.n, m=inst.m, cap_label=a.cap_label, c=c, seed=a.seed,
                          variant=a.variant, scale=scale, z_lp=sol.value, lb_heur=lb_heur, lb_used=lb,
                          fixed0=len(f0), fixed1=len(f1), fixed_share=round((len(f0) + len(f1)) / inst.n, 4),
                          rc_mode=how, rc_s=round(rc_s, 2), total_s=round(r["grb_s"] + rc_s, 2),
                          final_gap=gap_exit, incumbent=obj, **r)), flush=True)


if __name__ == "__main__":
    main()

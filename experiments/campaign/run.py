"""One run of the fixing campaign: an instance, a capacity, a configuration and a seed.

Configurations (Section "Campaign" of experiments/campaign/README.md):
  BASE    Gurobi on the full model;
  RC-H    variables fixed by the ordinary (canonical) reduced costs, LB = macroitem heuristic;
  BEST-H  variables fixed by the strongest reduced costs (THRESHOLD lifting), LB = heuristic;
  RC-S    as RC-H with the Strong LB (certified incumbent of phase 1, see certify_incumbents.py);
  BEST-S  as BEST-H with the Strong LB.
No MIP start, no cutoff: the LB enters only through the fixing.

Time accounting (end-to-end, budget TIME_LIMIT): the clock starts once the instance is
read (reading is common to all configurations and recorded apart).  It includes, for the
fixing configurations, the canonical sequence, its exact certificate, the heuristic (H),
the reduced costs and the lifting -- also when nothing ends up fixed -- and, for all, the
model construction and Gurobi.  Gurobi's TimeLimit is the budget left when it starts.
The Strong LB itself is given (its cost is reported apart, from phase 1).

A configuration whose fixing set is empty has exactly the model of BASE, and Gurobi with
one thread and the same seed follows the same path: it is not solved again ("derived"),
its preprocessing is recorded, and the tables combine it with the BASE run of the same
seed and its recorded trajectory (bound and incumbent over time).

One JSON line on stdout (appended by the driver); the final incumbent is saved as a
packed bit vector under --solutions.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(HERE))

TIME_LIMIT = float(os.environ.get("CAMPAIGN_TIME_LIMIT", 1800.0))   # override only for smoke tests
MEM_LIMIT_GB = 6.0
CONFIGS = ("BASE", "RC-H", "BEST-H", "RC-S", "BEST-S")


def code_version():
    try:
        sha = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "-C", ROOT, "status", "--porcelain", "--", "macroitems",
                                              "experiments/campaign", ":(exclude)experiments/campaign/results",
                                              "experiments/minelib_screening.py"], text=True).strip())
    except Exception:  # noqa: BLE001
        sha, dirty = "unknown", True
    return sha, dirty


def environment():
    import gurobipy
    import macroitems
    return dict(python=platform.python_version(), numpy=np.__version__,
                gurobi=".".join(map(str, gurobipy.gurobi.version())), macroitems=macroitems.__version__,
                platform=platform.platform(), cpu=platform.processor() or platform.machine())


def strong_lb(path, name, cap):
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        if f[0] == name and f[1] == cap:
            return Fraction(f[2])
    raise KeyError(f"no Strong LB for {name} {cap}")


def solve(inst, c, fix0, fix1, seed, budget, clock):
    """Gurobi on the model with the fixed variables as bounds; trajectory of incumbent and
    bound over the end-to-end clock."""
    import gurobipy as gp
    GRB = gp.GRB
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    m = gp.Model(env=env)
    m.Params.Threads = 1
    m.Params.Seed = seed
    m.Params.MIPGap = 0.0
    m.Params.MemLimit = MEM_LIMIT_GB
    m.Params.NodefileStart = 0.5
    lb = np.zeros(inst.n)
    ub = np.ones(inst.n)
    ub[fix0] = 0.0
    lb[fix1] = 1.0
    x = m.addMVar(inst.n, lb=lb, ub=ub, vtype=GRB.BINARY)
    m.addConstr(inst.w @ x <= c)
    a = inst.arcs
    m.addConstr(x[a[:, 0]] <= x[a[:, 1]])
    m.setObjective(inst.p @ x, GRB.MAXIMIZE)
    m.update()
    t_build = time.perf_counter() - clock
    left = budget - t_build
    out = dict(build_s=t_build)
    if left <= 0:
        out.update(status="time_limit", obj=None, bound=None, nodes=0, grb_s=0.0, traj=[], sol=None)
        return out
    m.Params.TimeLimit = left
    traj, inc = [], {"sol": None, "t": None, "val": -float("inf")}
    xs = x.tolist()

    def cb(model, where):                   # (end-to-end time, best incumbent, bound)
        if where == GRB.Callback.MIP:
            t = time.perf_counter() - clock
            bst, bnd = model.cbGet(GRB.Callback.MIP_OBJBST), model.cbGet(GRB.Callback.MIP_OBJBND)
            if not traj or bst != traj[-1][1] or (bnd != traj[-1][2] and t - traj[-1][0] >= 1.0):
                traj.append((round(t, 3), bst, bnd))
        elif where == GRB.Callback.MIPSOL:
            t = time.perf_counter() - clock
            val = model.cbGet(GRB.Callback.MIPSOL_OBJ)
            if val > inc["val"]:
                inc.update(sol=np.array(model.cbGetSolution(xs)) > 0.5, val=val, t=t)
                traj.append((round(t, 3), val, model.cbGet(GRB.Callback.MIPSOL_OBJBND)))
    t0 = time.perf_counter()
    status = None
    try:
        m.optimize(cb)
    except gp.GurobiError as e:
        if "memory" not in str(e).lower():
            raise
        status = "mem_limit"
    grb_s = time.perf_counter() - t0
    if status is None:
        status = {GRB.OPTIMAL: "optimal", GRB.TIME_LIMIT: "time_limit", GRB.MEM_LIMIT: "mem_limit",
                  GRB.INFEASIBLE: "infeasible"}.get(m.Status, str(m.Status))
    obj = bound = None
    sol = inc["sol"]
    nodes = None
    try:
        if m.SolCount > 0:
            obj = float(m.ObjVal)
            sol = np.asarray(x.X) > 0.5
        bound = float(m.ObjBound)
        nodes = int(m.NodeCount)
    except gp.GurobiError:                   # after "Out of memory" the model may not answer
        pass
    if obj is None and inc["sol"] is not None:
        obj = inc["val"]
    if bound is None and traj:
        bound = traj[-1][2]
    traj.append((round(time.perf_counter() - clock, 3), obj if obj is not None else -1e100,
                 bound if bound is not None else 1e100))          # state at exit
    out.update(status=status, obj=obj, bound=bound, nodes=nodes, grb_s=grb_s, traj=traj, sol=sol,
               best_found_s=inc["t"])
    m.dispose()
    env.dispose()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("instance")
    ap.add_argument("cap")
    ap.add_argument("config", choices=CONFIGS)
    ap.add_argument("seed", type=int)
    ap.add_argument("--minelib", default=os.environ.get(
        "MINELIB", os.path.join(ROOT, "..", "pckp-optimal-faces", "instances_raw", "minelib")))
    ap.add_argument("--cases", default=os.path.join(HERE, "cases.tsv"))
    ap.add_argument("--strong", default=os.path.join(HERE, "results", "strong_lb.tsv"))
    ap.add_argument("--solutions", default=os.path.join(HERE, "results", "solutions"))
    a = ap.parse_args()
    from macroitems import canonical_path
    from macroitems.fixing import exact_canonical_path, exact_heuristic, fix_variables
    from minelib_screening import load

    c = None
    for line in open(a.cases):
        f = line.rstrip("\n").split("\t")
        if not line.startswith("#") and f[0] == a.instance and f[1] == a.cap:
            c = float(f[2])
    if c is None:
        raise KeyError("case not in cases.tsv")
    sha, dirty = code_version()
    t0 = time.perf_counter()
    inst, scale, _ = load(os.path.join(a.minelib, a.instance))
    read_s = time.perf_counter() - t0
    clock = time.perf_counter()
    row = dict(instance=a.instance, cap=a.cap, c=c, config=a.config, seed=a.seed, n=inst.n, m=inst.m,
               scale=scale, time_limit=TIME_LIMIT, read_s=read_s, commit=sha, dirty=dirty)
    fix0 = np.zeros(inst.n, dtype=bool)
    fix1 = np.zeros(inst.n, dtype=bool)
    if a.config != "BASE":
        t = time.perf_counter()
        fpath = canonical_path(inst)
        row["path_s"] = time.perf_counter() - t
        t = time.perf_counter()
        path, _, rep = exact_canonical_path(inst, fpath)
        row["certify_s"] = time.perf_counter() - t
        row["repaired"] = rep["failed"] + rep["merged"]
        if a.config.endswith("-H"):
            t = time.perf_counter()
            lb, _ = exact_heuristic(inst, path, c)
            row["heur_s"] = time.perf_counter() - t
        else:
            lb = strong_lb(a.strong, a.instance, a.cap)
            row["heur_s"] = 0.0
        method = "rc" if a.config.startswith("RC") else "threshold"
        fx = fix_variables(inst, path, c, lb, method)
        row["fix_s"] = fx.stats["seconds"]
        row.update(lb=float(lb), lb_exact=str(lb), delta=float(fx.delta), method=method, exact=fx.exact,
                   fixed0=int(fx.fixed0.sum()), fixed1=int(fx.fixed1.sum()), by_rc=fx.by_rc,
                   by_lifting=fx.by_lifting, by_propagation=fx.by_propagation,
                   runs=fx.stats["runs"], early=fx.stats["early"])
        fix0, fix1 = fx.fixed0, fx.fixed1
    row["prep_s"] = time.perf_counter() - clock
    row["fixset"] = hashlib.sha256(np.packbits(fix0).tobytes() + np.packbits(fix1).tobytes()).hexdigest()[:16]
    if a.config != "BASE" and not (fix0.any() or fix1.any()):
        row.update(status="derived", derived_from="BASE")
    else:
        r = solve(inst, c, fix0, fix1, a.seed, TIME_LIMIT, clock)
        sol = r.pop("sol")
        row.update(r)
        if sol is not None:
            os.makedirs(a.solutions, exist_ok=True)
            fn = f"{a.instance}_{a.cap}_{a.config}_{a.seed}.npy"
            np.save(os.path.join(a.solutions, fn), np.packbits(sol))
            row["solution"] = fn
        if row["obj"] is not None and row["bound"] is not None:
            row["final_gap"] = abs(row["bound"] - row["obj"]) / max(abs(row["obj"]), 1e-12)
    row["total_s"] = time.perf_counter() - clock
    row["env"] = environment()
    print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()

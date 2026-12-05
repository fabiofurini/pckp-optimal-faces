"""Homogeneous screening of the MineLib instances for the fixing campaign (no Gurobi).

For one instance, at the capacities floor(alpha * w(M_q)) for alpha in ALPHAS and at
the library capacity ("own", reported with its equivalent alpha), one JSON line per
(capacity, lower bound) with

* size (n, m), the split F / H / Z, z_LP (exact), the lower bound and the gap Delta;
* the lower bound: ``H`` the macroitem heuristic (exact, available before any search)
  and ``S`` the externally supplied value of minelib_cases.tsv (``proven`` optimum or
  ``best_known``), where one exists;
* for each method of macroitems.fixing (rc, full, selective, threshold): the variables
  fixed directly by the canonical reduced costs, by lifting, by propagation, the work
  (maximum-flow runs, early stops, augmentations) and the times;
* the remaining model size (free variables, arcs between free variables);
* optionally (--highs) the reduced costs of the dual optimum returned by HiGHS, with
  the time of the LP solve and the variables they fix (float, tolerance HIGHS_TOL).

Every fixing of macroitems.fixing is certified in exact arithmetic; the HiGHS one is not.

    python experiments/minelib_screening.py <stem> [--highs] [--cases minelib_cases.tsv]
"""
import argparse
import json
import os
import sys
import time
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from macroitems import canonical_path, solution_from_path  # noqa: E402
from macroitems.fixing import (exact_canonical_path, exact_heuristic, exact_lp_value,  # noqa: E402
                               fix_variables)
from macroitems.formats import read_minelib_upit  # noqa: E402

ALPHAS = (0.05, 0.10, 0.25, 0.50, 0.75)
METHODS = ("rc", "full", "selective", "threshold")
HIGHS_TOL = 1e-6


def load(stem):
    """As minelib_common.load of the replication package: the instance scaled to
    integer data (when possible), the scale and the library capacity in scaled units."""
    inst = read_minelib_upit(stem)
    inst, scale = inst.scaled_to_integers()
    own = inst.meta.get("capacity", inst.meta.get("capacity_cpit_period"))
    return inst, scale, (float(own) if own else None)


def strong_bounds(path):
    out = {}
    if path and os.path.exists(path):
        for line in open(path):
            if line.startswith("#") or not line.strip():
                continue
            name, cap, val, kind = line.rstrip("\n").split("\t")
            out[(name, cap)] = (val, kind)
    return out


def remaining(inst, fixed):
    free = ~fixed
    a = inst.arcs
    return int(free.sum()), int((free[a[:, 0]] & free[a[:, 1]]).sum())


def highs_rc(inst, c, time_limit):
    from scipy.optimize import linprog
    from scipy.sparse import csr_matrix, vstack
    m = inst.m
    P = csr_matrix((np.r_[np.ones(m), -np.ones(m)],
                    (np.r_[np.arange(m), np.arange(m)], np.r_[inst.arcs[:, 0], inst.arcs[:, 1]])),
                   shape=(m, inst.n))
    A = vstack([csr_matrix(inst.w.reshape(1, -1)), P]).tocsr()
    t0 = time.perf_counter()
    r = linprog(-inst.p, A_ub=A, b_ub=np.r_[c, np.zeros(m)], bounds=(0, 1), method="highs",
                options=dict(time_limit=time_limit))
    secs = time.perf_counter() - t0
    if r.status != 0:
        return dict(status=f"highs:{r.status}", seconds=secs)
    y = -r.ineqlin.marginals
    lam, alpha = y[0], y[1:]
    mu = -r.upper.marginals
    div = np.zeros(inst.n)
    np.add.at(div, inst.arcs[:, 0], alpha)
    np.add.at(div, inst.arcs[:, 1], -alpha)
    s = inst.w * lam + mu + div - inst.p
    return dict(status="ok", seconds=secs, value=-r.fun, s=s, mu=mu)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stem")
    ap.add_argument("--cases", default=None, help="minelib_cases.tsv with the strong lower bounds")
    ap.add_argument("--highs", action="store_true")
    ap.add_argument("--highs-time", type=float, default=1800.0)
    ap.add_argument("--grid-only", action="store_true", help="only the grid and the library capacity")
    a = ap.parse_args()
    t0 = time.perf_counter()
    inst, scale, own = load(a.stem)
    t_load = time.perf_counter() - t0
    t0 = time.perf_counter()
    fpath = canonical_path(inst)
    t_path = time.perf_counter() - t0
    path, _, rep = exact_canonical_path(inst, fpath)
    # capacities as in the replication package: floor(X * w(M_q)) of the floating-point path
    Wq = float(fpath.W[fpath.q])
    strong = strong_bounds(a.cases)
    labels = [f"f{x}" for x in ALPHAS] + (["own"] if own else [])
    if not a.grid_only:
        labels += [cap for (nm, cap) in strong if nm == inst.name and cap not in labels]   # the v1.1.0 cases
    caps = [(lb_, own if lb_ == "own" else float(np.floor(float(lb_[1:]) * Wq))) for lb_ in labels]
    base = dict(name=inst.name, n=inst.n, m=inst.m, k_float=fpath.k, k=path.k, q=path.q, scale=scale,
                integral=bool(inst.is_integral()), load_s=t_load, path_s=t_path, certify_s=rep["seconds"],
                repair=dict(failed=rep["failed"], merged=rep["merged"], flows=rep["flows"]),
                Wq_exact_over_float=float(path.W[path.q]) / Wq)
    for label, c in caps:
        row0 = dict(base, cap=label, c=c, alpha=c / Wq, grid=label in [f"f{x}" for x in ALPHAS] or label == "own")
        sol = solution_from_path(inst, path, c)
        if sol.degenerate or not sol.H.any():
            print(json.dumps(dict(row0, status=f"degenerate:{sol.degenerate or 'empty'}")), flush=True)
            continue
        zlp = exact_lp_value(inst, sol, c)
        fsol = solution_from_path(inst, fpath, c)
        row0["z_lp_float_path"] = float(exact_lp_value(inst, fsol, c)) if not fsol.degenerate else None
        t1 = time.perf_counter()
        heur, _ = exact_heuristic(inst, path, c)
        t_heur = time.perf_counter() - t1
        row0.update(F=int(sol.F.sum()), H=int(sol.H.sum()), Z=int(sol.Z.sum()), z_lp=float(zlp), heur_s=t_heur)
        lbs = [("H", heur, "heuristic")]
        key = (inst.name, label)
        if key in strong:
            val, kind = strong[key]
            lbs.append(("S", Fraction(val) * Fraction(scale), kind))
        hi = None
        if a.highs:
            hi = highs_rc(inst, c, a.highs_time)
        for lbname, lb, kind in lbs:
            row = dict(row0, lb_kind=lbname, lb_source=kind, lb=float(lb), gap=float(zlp - lb),
                       gap_rel=float((zlp - lb) / zlp) if zlp else None)
            if lb > zlp:
                print(json.dumps(dict(row, status="lb_above_lp")), flush=True)
                continue
            sets = {}
            for m in METHODS:
                r = fix_variables(inst, path, c, lb, m)
                fixed = r.fixed0 | r.fixed1
                sets[m] = fixed
                st = {k: v for k, v in r.stats.items() if k != "values"}
                free, arcs = remaining(inst, fixed)
                row[m] = dict(fixed0=int(r.fixed0.sum()), fixed1=int(r.fixed1.sum()), by_rc=r.by_rc,
                              by_lifting=r.by_lifting, by_propagation=r.by_propagation, exact=r.exact,
                              free=free, free_arcs=arcs, **st)
            row["methods_agree"] = bool(np.array_equal(sets["full"], sets["selective"])
                                        and np.array_equal(sets["full"], sets["threshold"]))
            row["rc_subset_full"] = bool(not np.any(sets["rc"] & ~sets["full"]))
            if hi is not None:
                if hi["status"] != "ok":
                    row["highs"] = dict(status=hi["status"], seconds=hi["seconds"])
                else:
                    d = float(zlp - lb)
                    tol = HIGHS_TOL * max(1.0, abs(d))
                    f0 = hi["s"] > d + tol
                    f1 = hi["mu"] > d + tol
                    fx = f0 | f1
                    free, arcs = remaining(inst, fx)
                    row["highs"] = dict(status="ok", seconds=hi["seconds"], value=hi["value"],
                                        value_err=hi["value"] - float(zlp), fixed0=int(f0.sum()),
                                        fixed1=int(f1.sum()), free=free, free_arcs=arcs,
                                        outside_full=int((fx & ~sets["full"]).sum()),
                                        outside_rc=int((fx & ~sets["rc"]).sum()),
                                        rc_outside_highs=int((sets["rc"] & ~fx).sum()))
            print(json.dumps(dict(row, status="ok")), flush=True)


if __name__ == "__main__":
    main()

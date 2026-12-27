"""Pilot run: one case, one configuration, one seed.  Same protocol as the paper's campaign
(experiments/campaign/run.py: solve(), 1800 s end-to-end, 6 GB, 1 thread, no start, no cutoff).
  UP          fix to 0 the items outside the ultimate pit M_q
  KNOWN-H     UP + closure-weight test + block pegging with the canonical dual (LB = heuristic)
  BESTK-H     UP + closure-weight test + strongest reduced costs (THRESHOLD, exact; LB = heuristic)
  KNOWN-S, BESTK-S   the same two with the strong lower bound S (strong_lb.tsv) instead of the heuristic
Block pegging is in floating point with a safety margin (it only fixes when Theta exceeds
Delta by a relative 1e-7)."""
import sys, os, json, time, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # root of the replication package
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments")); sys.path.insert(0, os.path.join(ROOT, "experiments", "campaign"))
import run as camp
from static_fixing import cone, csr          # noqa: E402  (static_fixing only defines at import? see guard)
from macroitems import canonical_path
from macroitems.path import solution_from_path
from macroitems.fixing import exact_canonical_path, exact_heuristic, fix_variables, exact_lp_value
from minelib_screening import load

def main():
    name, cap, config, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    c = None
    for l in open(os.path.join(ROOT, "experiments/campaign/cases.tsv")):
        f = l.rstrip("\n").split("\t")
        if not l.startswith("#") and f[0] == name and f[1] == cap:
            c = float(f[2])
    t0 = time.perf_counter()
    inst, scale, _ = load(os.path.join(ROOT, "instances_raw", "minelib", name))
    read_s = time.perf_counter() - t0
    clock = time.perf_counter()
    n, a = inst.n, inst.arcs
    row = dict(instance=name, cap=cap, c=c, config=config, seed=seed, n=n, m=inst.m, read_s=read_s,
               time_limit=camp.TIME_LIMIT)
    camp.MEM_LIMIT_GB = float(os.environ.get("PILOT_MEM_GB", camp.MEM_LIMIT_GB))
    row["mem_limit_gb"] = camp.MEM_LIMIT_GB
    if config == "BASE":
        row["prep_s"] = 0.0
        r = camp.solve(inst, c, np.zeros(0, np.int64), np.zeros(0, np.int64), seed, camp.TIME_LIMIT, clock)
        r.pop("sol", None); row.update(r); row["fixed_pct"] = 0.0
        row["total_s"] = time.perf_counter() - clock
        print(json.dumps(row), flush=True); return
    path = exact_canonical_path(inst, canonical_path(inst))[0]
    row["path_s"] = time.perf_counter() - clock
    lev = path.level_of_item(n)
    lam = np.asarray(path.ratios, float)
    fix0 = lam[lev - 1] <= 0 if config in ("UP", "KNOWN-H", "BESTK-H", "KNOWN-S", "BESTK-S") else np.zeros(n, bool)
    fix1 = np.zeros(n, bool)
    row["up"] = int(fix0.sum())
    if config != "UP":
        greq = csr(n, a[:, 0], a[:, 1])
        if config in ("KNOWN-H", "BESTK-H", "KNOWN-S", "BESTK-S"):
            t = time.perf_counter()
            cw, _ = cone(n, greq, inst.w, c, np.ones(n, np.uint8))
            row["cw_s"] = time.perf_counter() - t
            row["cw"] = int(cw.sum())
            fix0 |= cw
        sol = solution_from_path(inst, path, c)
        t = time.perf_counter()
        if config.endswith("-S"):
            lb = camp.strong_lb(os.path.join(ROOT, "experiments/campaign/results/strong_lb.tsv"), name, cap)
        else:
            lb, _ = exact_heuristic(inst, path, c)
        row["heur_s"] = time.perf_counter() - t
        delta = float(exact_lp_value(inst, sol, c) - lb)
        row.update(lb=float(lb), delta=delta)
        t = time.perf_counter()
        if config in ("KNOWN-H", "KNOWN-S"):
            h = int(lev[np.flatnonzero(sol.H)[0]])
            rcf = inst.w * np.abs(lam[lev - 1] - lam[h - 1])
            thr = delta * (1 + 1e-7) + 1e-7
            gsucc = csr(n, a[:, 1], a[:, 0])
            bz, _ = cone(n, greq, rcf, thr, sol.Z.astype(np.uint8))
            bf, _ = cone(n, gsucc, rcf, thr, sol.F.astype(np.uint8))
            fix0 |= bz; fix1 |= bf
        elif config in ("BESTK-H", "BEST-H", "RC-H", "BEST-S", "RC-S", "BESTK-S"):
            fx = fix_variables(inst, path, c, lb, "rc" if config.startswith("RC") else "threshold")
            fix0 |= fx.fixed0; fix1 |= fx.fixed1
        else:
            raise SystemExit("unknown config")
        row["fix_s"] = time.perf_counter() - t
    assert not (fix0 & fix1).any()
    row["fixed0"], row["fixed1"] = int(fix0.sum()), int(fix1.sum())
    row["fixed_pct"] = 100.0 * (fix0.sum() + fix1.sum()) / n
    row["prep_s"] = time.perf_counter() - clock
    row["fixset"] = hashlib.sha256(np.packbits(fix0).tobytes() + np.packbits(fix1).tobytes()).hexdigest()[:16]
    if not (fix0.any() or fix1.any()):          # same model as BASE: outcome = BASE run + preprocessing
        row.update(status="derived", derived_from="BASE", total_s=time.perf_counter() - clock)
        print(json.dumps(row), flush=True); return
    r = camp.solve(inst, c, np.flatnonzero(fix0), np.flatnonzero(fix1), seed, camp.TIME_LIMIT, clock)
    r.pop("sol", None)
    row.update(r)
    row["total_s"] = time.perf_counter() - clock
    print(json.dumps(row), flush=True)

if __name__ == "__main__":
    main()

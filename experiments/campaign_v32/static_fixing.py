"""Static count of the variables fixed by each technique on the MineLib cases (no Gurobi).
UP: outside the ultimate pit M_q.  CW: closure weight w(cl(i)) > c (Samphaiboon-Yamada).
BP: block pegging with the canonical dual (You-Yamada): sum of canonical reduced costs over
the cone of i inside its region > Delta.  RC / BEST: as in the paper (exact).
BP uses floating point: diagnostic counts, not certified."""
import sys, os, json, time, ctypes
from fractions import Fraction
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # root of the replication package
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments"))
from macroitems import canonical_path
from macroitems.path import solution_from_path
from macroitems.fixing import exact_canonical_path, exact_heuristic, fix_variables, exact_data, exact_lp_value
from minelib_screening import load

lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "libcone.so"))
P64 = np.ctypeslib.ndpointer(np.int64, flags="C"); PD = np.ctypeslib.ndpointer(np.float64, flags="C")
PU8 = np.ctypeslib.ndpointer(np.uint8, flags="C")
lib.cone_test.argtypes = [ctypes.c_int64, P64, P64, PD, ctypes.c_double, PU8, PU8, P64]
lib.cone_test.restype = ctypes.c_int

def csr(n, src, dst):
    o = np.argsort(src, kind="stable")
    ptr = np.zeros(n + 1, np.int64); np.add.at(ptr, src + 1, 1); ptr = np.cumsum(ptr)
    return ptr, np.ascontiguousarray(dst[o], dtype=np.int64)

def cone(n, g, val, thr, active):
    out = np.zeros(n, np.uint8); vis = np.zeros(1, np.int64)
    lib.cone_test(n, g[0], g[1], np.ascontiguousarray(val, np.float64), float(thr),
                  np.ascontiguousarray(active, np.uint8), out, vis)
    return out.astype(bool), int(vis[0])

CASES = os.path.join(ROOT, "experiments/campaign/cases.tsv")
STRONG = os.path.join(ROOT, "experiments/campaign/results/strong_lb.tsv")
def _main():
    cases = [l.rstrip("\n").split("\t") for l in open(CASES) if l.strip() and not l.startswith("#")]
    strong = {}
    for l in open(STRONG):
        if l.strip() and not l.startswith("#"):
            f = l.rstrip("\n").split("\t"); strong[(f[0], f[1])] = Fraction(f[2])
    only = sys.argv[1:]
    insts = [x for x in dict.fromkeys(c[0] for c in cases) if not only or x in only]
    for name in insts:
        t0 = time.perf_counter()
        inst, scale, _ = load(os.path.join(ROOT, "instances_raw", "minelib", name))
        n, a = inst.n, inst.arcs
        path = exact_canonical_path(inst, canonical_path(inst))[0]
        lev = path.level_of_item(n)
        lam = np.asarray(path.ratios, float)
        outside = lam[lev - 1] <= 0                         # not in the ultimate pit M_q
        greq = csr(n, a[:, 0], a[:, 1])                     # i -> its direct requirements
        gsucc = csr(n, a[:, 1], a[:, 0])                    # i -> the items that require it
        t_path = time.perf_counter() - t0
        for c_row in [r for r in cases if r[0] == name]:
            cap, c = c_row[1], float(c_row[2])
            t1 = time.perf_counter()
            cw, cw_vis = cone(n, greq, inst.w, c, np.ones(n, np.uint8))
            t_cw = time.perf_counter() - t1
            sol = solution_from_path(inst, path, c)
            h = int(lev[np.flatnonzero(sol.H)[0]])
            lam_h = lam[h - 1]
            rcf = inst.w * np.abs(lam[lev - 1] - lam_h)      # canonical reduced costs (float)
            AZ = int((sol.Z[a[:, 0]] & sol.Z[a[:, 1]]).sum()); AF = int((sol.F[a[:, 0]] & sol.F[a[:, 1]]).sum())
            deg = np.zeros(n, np.int64)
            for R in (sol.Z, sol.F):
                k = R[a[:, 0]] & R[a[:, 1]]; np.add.at(deg, a[k, 0], 1); np.add.at(deg, a[k, 1], 1)
            isolated = int((((sol.Z | sol.F)) & (deg == 0)).sum())
            hlb, _ = exact_heuristic(inst, path, c)
            p_, w_ = exact_data(inst)
            zlp = exact_lp_value(inst, sol, c)
            for tag, lb in (("H", hlb), ("S", strong.get((name, cap)))):
                if lb is None:
                    continue
                delta = float(zlp - lb)
                r = dict(instance=name, cap=cap, n=n, m=inst.m, lb=tag, F=int(sol.F.sum()), H=int(sol.H.sum()),
                         Z=int(sol.Z.sum()), AZ=AZ, AF=AF, isolated_FZ=isolated, path_s=round(t_path, 1),
                         cw_s=round(t_cw, 1), cw_visits=cw_vis)
                fx_rc = fix_variables(inst, path, c, lb, "rc")
                t2 = time.perf_counter()
                fx_best = fix_variables(inst, path, c, lb, "threshold")
                r["best_s"] = round(time.perf_counter() - t2, 1)
                t2 = time.perf_counter()
                bpZ, _ = cone(n, greq, rcf, delta, sol.Z.astype(np.uint8))
                bpF, _ = cone(n, gsucc, rcf, delta, sol.F.astype(np.uint8))
                r["bp_s"] = round(time.perf_counter() - t2, 1)
                sets = dict(UP=outside, CW=cw, RC=fx_rc.fixed0 | fx_rc.fixed1, BP=bpZ | bpF,
                            BEST=fx_best.fixed0 | fx_best.fixed1)
                sets["UP+CW"] = sets["UP"] | sets["CW"]
                sets["UP+CW+BP"] = sets["UP+CW"] | sets["BP"]
                sets["BEST+UP+CW"] = sets["BEST"] | sets["UP+CW"]
                for k, s in sets.items():
                    r[k] = round(100 * s.sum() / n, 2)
                r["BEST_not_in_UP+CW+BP"] = round(100 * (sets["BEST"] & ~sets["UP+CW+BP"]).sum() / n, 2)
                r["BP_not_in_BEST"] = int((sets["BP"] & ~sets["BEST"]).sum())     # should be 0 (theory)
                print(json.dumps(r), flush=True)


if __name__ == "__main__":
    _main()

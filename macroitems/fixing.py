"""Certified reduced-cost fixing for the PCKP, with ordinary and strongest reduced costs.

Given a capacity c and a lower bound LB on the integer optimum, an item of the null
region Z can be fixed to 0, and an item of the full region F to 1, when its reduced
cost exceeds Delta = z_LP - LB: every solution of value >= LB is kept.  Methods:

``rc``          the reduced costs of the canonical dual optimum (Corollary
                cor:canonical), w_i |lambda_r - lambda_h| for i in I_r;
``full``        the strongest reduced costs over the dual optimal face (Proposition
                prop:reduced), all of them, by the incremental tree engine;
``selective``   the strongest reduced costs only of the items that ``rc`` does not
                fix and that no fixed item forces;
``threshold``   as ``selective``, and the flow pushed for an item stops as soon as it
                certifies that the strongest reduced cost exceeds Delta.

Certificate.  Every decision rests on a dual feasible point verified in exact
arithmetic (:func:`exact_canonical_path`): the canonical point of Corollary
cor:canonical, whose value is p(F) + lambda_h (c - w(F)) and whose region flows make
the whole dual face of the method available.  The floating-point canonical sequence is
verified macroitem by macroitem and, where a tolerance merged two breakpoints, repaired
by exact bisection; z_LP and Delta are then exact.

Fixing is closed under precedence: if k requires i (k in Z) every closed set containing
k contains i, so s*_k >= s*_i, and x_i = 0 forces x_k = 0; symmetrically on F.  Every
method returns a fixing set closed in this sense, and reports how many items were fixed
directly by a reduced cost and how many by propagation.  In exact arithmetic ``full``,
``selective`` and ``threshold`` return the same set: the items whose strongest reduced
cost exceeds Delta.

Numerics.  Nothing is decided in floating point.  The data are the decimal numbers they
represent (each float is read through its shortest decimal representation); lambda_h,
the values b_i = p_i - lambda_h w_i, z_LP, LB and Delta are exact rationals.  On each
region the values are scaled to coprime integers b~ (b = u b~ for a rational unit u)
and passed to the engine in 128-bit arithmetic.  If sum |b~| >= 2^120 they are first
divided by 2^s and rounded down, v' = floor(b~ / 2^s): the region stays feasible
(v'(C) <= b~(C) / 2^s < 0), and for every item the engine value s' satisfies
s~ >= 2^s (s' - n_region), a certified lower bound; fixing then uses that bound.  With
s = 0 (the usual case) every value is exact.  The integer threshold is
T = floor(Delta / u) + 1, so that s* > Delta iff s~ >= T.
"""
from __future__ import annotations

import dataclasses
import math
import time
from fractions import Fraction
from typing import Optional

import numpy as np

from .instance import Instance
from .path import MacroitemPath, solution_from_path

__all__ = ["exact_data", "exact_heuristic", "exact_lp_value", "exact_canonical_path", "certify_canonical_dual",
           "fix_variables",
           "FixResult"]

_BITS = 120                 # sum |values| < 2^120 inside the 128-bit engine
_MODES = {"full": 0, "selective": 1, "threshold": 2}


def _fr(x) -> Fraction:
    return Fraction(repr(float(x)))


def exact_data(inst: Instance):
    """Profits and weights as exact rationals (cached on the instance)."""
    key = "_exact_pw"
    if key not in inst.extra:
        inst.extra[key] = ([_fr(x) for x in inst.p.tolist()], [_fr(x) for x in inst.w.tolist()])
    return inst.extra[key]


def exact_lp_value(inst: Instance, sol, c) -> Fraction:
    """z_LP(c) = p(F) + lambda_h (c - w(F)), exactly."""
    p, w = exact_data(inst)
    F = np.flatnonzero(sol.F).tolist()
    pF, wF = sum((p[i] for i in F), Fraction(0)), sum((w[i] for i in F), Fraction(0))
    H = np.flatnonzero(sol.H).tolist()
    if not H:
        return pF
    lam = sum((p[i] for i in H), Fraction(0)) / sum((w[i] for i in H), Fraction(0))
    return pF + lam * (_fr(c) - wF)


def exact_heuristic(inst: Instance, path: MacroitemPath, c):
    """The macroitem heuristic of :func:`macroitems.stats.heuristic_integer` (M_{h-1}
    plus a greedy fill of the split macroitem), with the capacity check and the value
    in exact arithmetic.  Returns (value, selected mask) of a feasible solution."""
    p, w = exact_data(inst)
    sol = solution_from_path(inst, path, c)
    sel = sol.F.copy()
    cap = _fr(c) - sum((w[i] for i in np.flatnonzero(sel).tolist()), Fraction(0))
    cur = sum((p[i] for i in np.flatnonzero(sel).tolist()), Fraction(0))
    best, best_sel = cur, sel.copy()
    if sol.degenerate == "slack" or not sol.H.any():
        return best, best_sel
    inD = sol.H
    a = inst.arcs
    arcsD = a[inD[a[:, 0]] & inD[a[:, 1]]] if inst.m else np.zeros((0, 2), np.int64)
    npre = np.zeros(inst.n, dtype=np.int64)
    if arcsD.shape[0]:
        np.add.at(npre, arcsD[:, 0], 1)
    order_idx = np.argsort(arcsD[:, 1], kind="stable")
    heads, tails = arcsD[order_idx, 1], arcsD[order_idx, 0]
    starts = np.searchsorted(heads, np.arange(inst.n + 1))
    ratio = inst.p / inst.w                     # only orders the greedy choices
    ready = set(int(i) for i in np.flatnonzero(inD) if npre[i] == 0)
    while ready:
        i = max(ready, key=lambda j: (ratio[j], -j))
        ready.discard(i)
        if w[i] > cap:
            continue
        if p[i] <= 0 and ratio[i] < 0 and not np.any(inst.p[tails[starts[i]:starts[i + 1]]] > 0):
            continue
        sel[i] = True
        cap -= w[i]
        cur += p[i]
        if cur > best:
            best, best_sel = cur, sel.copy()
        for j in tails[starts[i]:starts[i + 1]]:
            npre[j] -= 1
            if npre[j] == 0:
                ready.add(int(j))
    return best, best_sel


def _engine(nodes_n, u, v, vals, thr, mode, status=None):
    from .fastrc import _library
    vhi, vlo = _split128(vals)
    ohi = np.zeros(nodes_n, dtype=np.int64)
    olo = np.zeros(nodes_n, dtype=np.uint64)
    if status is None:
        status = np.zeros(nodes_n, dtype=np.uint8)
    st = np.zeros(8)
    code = _library().rc_tree128(int(nodes_n), int(u.size), u, v, vhi, vlo, ohi, olo,
                                 int(thr >> 64), int(thr & 0xFFFFFFFFFFFFFFFF), mode, status, st)
    return code, ohi, olo, status, st


def _coprime(vals):
    """Integers bt and a rational unit with vals = unit * bt."""
    D = 1
    for x in vals:
        D = D * x.denominator // math.gcd(D, x.denominator)
    bt = [int(x * D) for x in vals]
    G = 0
    for x in bt:
        G = math.gcd(G, abs(x))
    G = G or 1
    return [x // G for x in bt], Fraction(G, D)


def _ratio(p, w, idx):
    return sum((p[i] for i in idx), Fraction(0)) / sum((w[i] for i in idx), Fraction(0))


def _closure_at(inst, idx, lam, mode, arcs=None):
    """On the items idx (arcs inside idx only; ``arcs``, if given, are the indices of a
    superset of them), values p_i - lam w_i as coprime integers.
    mode 3: True iff every closed subset has value <= 0 (rounded up if too wide: still
    conservative).  mode 4: the minimal closed subset of maximum value and whether that
    value is positive (exact; refuses values too wide for the engine)."""
    p, w = exact_data(inst)
    nodes = np.asarray(idx, dtype=np.int64)
    pos = inst.extra.get("_scratch_pos")
    if pos is None or pos.size != inst.n:
        pos = inst.extra["_scratch_pos"] = -np.ones(inst.n, dtype=np.int64)
    pos[nodes] = np.arange(nodes.size)
    a = inst.arcs if arcs is None else inst.arcs[arcs]
    if a.size:
        pu, pv = pos[a[:, 0]], pos[a[:, 1]]
        keep = (pu >= 0) & (pv >= 0)
        u, v = pu[keep].astype(np.int32), pv[keep].astype(np.int32)
    else:
        u = v = np.zeros(0, dtype=np.int32)
    pos[nodes] = -1
    bt, _ = _coprime([p[i] - lam * w[i] for i in idx])
    shift = max(0, sum(abs(x) for x in bt).bit_length() - _BITS)
    if shift:
        if mode == 4:
            raise OverflowError("values too wide for an exact maximum closure")
        bt = [-((-x) >> shift) for x in bt]         # rounding UP: v(C) <= 2^s ceil(v/2^s)(C)
    code, _, _, status, _ = _engine(nodes.size, u, v, bt, 0, mode)
    if mode == 3:
        return code == 0
    if code != 0:
        raise RuntimeError(f"rc_tree128 failed with code {code}")
    inC = status == 1
    return sum(x for x, f in zip(bt, inC.tolist()) if f) > 0, nodes[inC].tolist()


def _split_exact(inst, idx, arcs=None):
    """Exact bisection (as canonical_path) on the segment idx: the hull pieces, in order,
    each with a feasible flow (its maximum closure at its own ratio has value 0)."""
    p, w = exact_data(inst)
    out, stack = [], [list(idx)]
    while stack:
        D = stack.pop()
        lam = _ratio(p, w, D)
        pos, C = _closure_at(inst, D, lam, 4, arcs)
        if pos and 0 < len(C) < len(D):
            Cs = set(C)
            stack.append([i for i in D if i not in Cs])      # processed after C
            stack.append(C)
        else:
            out.append((D, lam))
    return out


def exact_canonical_path(inst: Instance, path: Optional[MacroitemPath] = None):
    """The canonical sequence certified in exact arithmetic, repaired where needed.

    The floating-point sequence (canonical_path) is checked macroitem by macroitem: exact
    ratios lambda_r = p(I_r)/w(I_r), and a feasible flow with divergence p_i - lambda_r w_i
    on every I_r (one maximum flow).  A macroitem that fails (a tolerance merged two
    breakpoints) is re-split by exact bisection; adjacent pieces whose ratios do not
    strictly decrease are merged and re-split (pool-adjacent-violators), so the result has
    strictly decreasing exact ratios and a feasible flow on every macroitem.  The prefixes
    must be closed (checked).  Then at every capacity inside I_h the point of Corollary
    cor:canonical is dual feasible and x = 1_F + theta 1_H primal feasible with the same
    value: both are optimal, z_LP is exact, and every fixing decision of
    :func:`fix_variables` rests on this certificate.

    Returns (path, exact ratios, report); cached on the instance."""
    from .path import canonical_path
    key = "_exact_path"
    cached = inst.extra.get(key)
    if cached is not None and (path is None or path is cached[0] or path is cached[1]):
        return cached[1], cached[2], cached[3]
    t0 = time.perf_counter()
    if path is None:
        path = canonical_path(inst)
    p, w = exact_data(inst)
    segs = []                                   # [(items, lam)], strictly decreasing lam
    report = dict(k_in=path.k, failed=0, merged=0, flows=0)

    # arcs grouped by the floating-point macroitem that contains both ends
    lev0 = path.level_of_item(inst.n)
    a = inst.arcs
    same = np.flatnonzero(lev0[a[:, 0]] == lev0[a[:, 1]]) if inst.m else np.zeros(0, np.int64)
    order = same[np.argsort(lev0[a[same, 0]], kind="stable")]
    bounds = np.searchsorted(lev0[a[order, 0]], np.arange(path.k + 2))

    def arcs_of(r):                             # arcs inside float macroitem r (1-based)
        return order[bounds[r]:bounds[r + 1]]

    def push(piece):
        segs.append(piece)
        while len(segs) >= 2 and not segs[-1][1] < segs[-2][1]:
            (Y, ly), (X, lx) = segs.pop(), segs.pop()
            report["merged"] += 1
            D = X + Y
            if ly == lx:                        # a union of feasible pieces of equal ratio is feasible
                segs.append((D, lx))
                continue
            pieces = _split_exact(inst, D)       # rare: all arcs scanned
            report["flows"] += len(pieces)
            for pc in pieces:
                push(pc)

    for r, I in enumerate(path.macroitems, 1):
        idx = I.tolist()
        lam = _ratio(p, w, idx)
        report["flows"] += 1
        if _closure_at(inst, idx, lam, 3, arcs_of(r)):
            push((idx, lam))
        else:
            report["failed"] += 1
            pieces = _split_exact(inst, idx, arcs_of(r))
            report["flows"] += len(pieces)
            for pc in pieces:
                push(pc)
    lev = np.zeros(inst.n, dtype=np.int64)
    for r, (D, _) in enumerate(segs, 1):
        lev[D] = r
    if a.size and np.any(lev[a[:, 1]] > lev[a[:, 0]]):
        raise ValueError("a prefix of the certified sequence is not closed")
    lam = [l_ for _, l_ in segs]
    report.update(k_out=len(segs), seconds=time.perf_counter() - t0)
    if not report["failed"] and not report["merged"]:
        inst.extra[key] = (path, path, lam, report)         # certified as it is
        return path, lam, report
    macro = [np.sort(np.asarray(D, dtype=np.int64)) for D, _ in segs]
    P = np.concatenate([[0.0], np.cumsum([float(sum((p[i] for i in D), Fraction(0))) for D, _ in segs])])
    W = np.concatenate([[0.0], np.cumsum([float(sum((w[i] for i in D), Fraction(0))) for D, _ in segs])])
    out = MacroitemPath(macro, np.array([float(x) for x in lam]), P, W, path.n_maxflow + report["flows"],
                        path.seconds + time.perf_counter() - t0, path.method + "+exact")
    report["seconds"] = time.perf_counter() - t0
    inst.extra[key] = (path, out, lam, report)
    return out, lam, report


def certify_canonical_dual(inst: Instance, path: MacroitemPath) -> list:
    """Strict check, no repair: the exact ratios if ``path`` passes the certificate of
    :func:`exact_canonical_path` unchanged, otherwise ``ValueError``."""
    out, lam, rep = exact_canonical_path(inst, path)
    if out is not path and (rep["failed"] or rep["merged"]):
        raise ValueError(f"the path is not certified: {rep['failed']} macroitems without a feasible flow, "
                         f"{rep['merged']} merges for non-decreasing ratios")
    return lam


@dataclasses.dataclass
class FixResult:
    method: str
    fixed0: np.ndarray          # items of Z fixed to 0
    fixed1: np.ndarray          # items of F fixed to 1
    by_rc: int                  # fixed directly by the ordinary (canonical) reduced cost
    by_lifting: int             # fixed directly by a strongest reduced cost (rc did not)
    by_propagation: int         # fixed because a fixed item forces them
    delta: Fraction
    exact: bool                 # every engine value exact (no rounding shift)
    stats: dict                 # times (s) and counters of the engine

    @property
    def n_fixed(self) -> int:
        return int(self.fixed0.sum() + self.fixed1.sum())


def _canonical_rc(inst, path, sol, h):
    """Exact canonical reduced costs w_i |lambda_r - lambda_h| on F and Z."""
    p, w = exact_data(inst)
    lam = exact_canonical_path(inst, path)[1]
    if not lam[h - 1] > 0:
        raise ValueError("lambda_h must be positive (capacity below w(M_q))")
    lev = path.level_of_item(inst.n)
    rc = {}
    for i in np.flatnonzero(sol.F | sol.Z).tolist():
        rc[i] = w[i] * abs(lam[lev[i] - 1] - lam[h - 1])
    return rc


def _region_arrays(inst, mask, reverse):
    nodes = np.flatnonzero(mask)
    pos = -np.ones(inst.n, dtype=np.int64)
    pos[nodes] = np.arange(nodes.size)
    a = inst.arcs
    keep = mask[a[:, 0]] & mask[a[:, 1]] if inst.m else np.zeros(0, bool)
    u, v = pos[a[keep, 0]], pos[a[keep, 1]]
    if reverse:
        u, v = v, u
    return nodes, u.astype(np.int32), v.astype(np.int32)


def _split128(xs):
    hi = np.array([x >> 64 for x in xs], dtype=np.int64)
    lo = np.array([x & 0xFFFFFFFFFFFFFFFF for x in xs], dtype=np.uint64)
    return hi, lo


def _propagate(n_nodes, u, v, seeds):
    """Close a set of region nodes under 'requires': u requires v (arc u -> v), so a
    fixed v fixes u.  Returns the closed boolean mask."""
    fixed = np.zeros(n_nodes, dtype=bool)
    fixed[seeds] = True
    if u.size == 0:
        return fixed
    order = np.argsort(v, kind="stable")
    vs, us = v[order], u[order]
    starts = np.searchsorted(vs, np.arange(n_nodes + 1))
    stack = list(np.flatnonzero(fixed))
    while stack:
        x = stack.pop()
        for y in us[starts[x]:starts[x + 1]]:
            if not fixed[y]:
                fixed[y] = True
                stack.append(int(y))
    return fixed


def fix_variables(inst: Instance, path: MacroitemPath, c, lb, method: str = "threshold") -> FixResult:
    """Fix the variables whose reduced cost exceeds Delta = z_LP(c) - lb (see module
    docstring).  ``lb`` is the value of a feasible solution (int, float or Fraction;
    a float is read as the decimal number it represents)."""
    t0 = time.perf_counter()
    path = exact_canonical_path(inst, path)[0]
    sol = solution_from_path(inst, path, c)
    if sol.degenerate or not sol.H.any():
        raise ValueError("fixing needs a nondegenerate capacity (nonempty split macroitem)")
    lev = path.level_of_item(inst.n)
    h = int(lev[np.flatnonzero(sol.H)[0]])
    p, w = exact_data(inst)
    zlp = exact_lp_value(inst, sol, c)
    lb = lb if isinstance(lb, Fraction) else (Fraction(lb) if isinstance(lb, int) else _fr(lb))
    delta = zlp - lb
    if delta < 0:
        raise ValueError("the lower bound exceeds the LP value")
    rc = _canonical_rc(inst, path, sol, h)
    t_rc = time.perf_counter() - t0
    H = np.flatnonzero(sol.H).tolist()
    lam = sum((p[i] for i in H), Fraction(0)) / sum((w[i] for i in H), Fraction(0))
    fixed0 = np.zeros(inst.n, dtype=bool)
    fixed1 = np.zeros(inst.n, dtype=bool)
    counts = dict(by_rc=0, by_lifting=0, by_propagation=0)
    stats = dict(rc_seconds=t_rc, lift_seconds=0.0, base_seconds=0.0, runs=0, early=0, augments=0, relabels=0,
                 region_items=0, pre_certified=0, propagated=0, shift=0)
    exact = True
    for mask, sign, reverse, target in ((sol.Z, 1, False, fixed0), (sol.F, -1, True, fixed1)):
        if not mask.any():
            continue
        nodes, u, v = _region_arrays(inst, mask, reverse)
        nl = nodes.tolist()
        direct = np.array([rc[i] > delta for i in nl], dtype=bool)
        if method == "rc":
            closed = _propagate(nodes.size, u, v, np.flatnonzero(direct))
            target[nodes[closed]] = True
            counts["by_rc"] += int(direct.sum())
            counts["by_propagation"] += int((closed & ~direct).sum())
            continue
        # region values b = p - lambda w (Z) or -b (F), as coprime integers: b = unit * bt
        bt, unit = _coprime([sign * (p[i] - lam * w[i]) for i in nl])
        T = math.floor(delta / unit) + 1                      # s* > delta  iff  s~ >= T
        total = sum(abs(x) for x in bt)
        shift = max(0, total.bit_length() - _BITS)
        if shift:
            exact = False
            bt = [x >> shift for x in bt]                     # floor division by 2^shift
            T = nodes.size + -(-T // (1 << shift))            # s' >= T' certifies s~ >= T
        stats["shift"] = max(stats["shift"], shift)
        stats["region_items"] += int(nodes.size)
        status = np.zeros(nodes.size, dtype=np.uint8)
        if method in ("selective", "threshold"):
            status[direct] = 1
        code, ohi, olo, status, st = _engine(nodes.size, u, v, bt, T, _MODES[method], status)
        if code != 0:
            raise RuntimeError(f"rc_tree128 failed with code {code}")
        stats["base_seconds"] += st[0]
        stats["lift_seconds"] += st[1]
        stats["runs"] += int(st[2])
        stats["early"] += int(st[3])
        stats["augments"] += int(st[4])
        stats["relabels"] += int(st[5])
        stats["pre_certified"] += int(st[6])
        stats["propagated"] += int(st[7])
        if method == "full":
            out = [(int(h_) << 64) | int(l_) for h_, l_ in zip(ohi.tolist(), olo.tolist())]
            lifted = np.array([x >= T for x in out], dtype=bool)
            # exact: {s* > delta} contains the rc set and is closed under 'requires';
            # with a rounding shift the bounds may miss some, so close it explicitly
            closed = _propagate(nodes.size, u, v, np.flatnonzero(lifted | direct))
            target[nodes[closed]] = True
            counts["by_rc"] += int(direct.sum())
            counts["by_lifting"] += int((lifted & ~direct).sum())
            counts["by_propagation"] += int((closed & ~lifted & ~direct).sum())
            stats.setdefault("values", {})[("Z" if sign == 1 else "F")] = (nodes, out, unit, shift)
        else:
            fixed = status > 0
            target[nodes[fixed]] = True
            counts["by_rc"] += int((status == 1).sum())
            counts["by_lifting"] += int((status == 2).sum())
            counts["by_propagation"] += int((status == 3).sum())
    stats["seconds"] = time.perf_counter() - t0
    return FixResult(method, fixed0, fixed1, counts["by_rc"], counts["by_lifting"], counts["by_propagation"],
                     delta, exact, stats)

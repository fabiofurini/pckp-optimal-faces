"""The macroitem integer heuristic: a feasible integer value available before
any search, used as the lower bound LB of reduced-cost fixing."""
from __future__ import annotations

import numpy as np

from .instance import Instance
from .path import MacroitemPath, solution_from_path


def heuristic_integer(inst: Instance, path: MacroitemPath, c: float) -> float:
    """Integer feasible value: M_{h-1} plus a greedy fill of the split macroitem
    (items in ratio order whose prerequisites are already selected)."""
    sol = solution_from_path(inst, path, c)
    if sol.degenerate == "slack" or not sol.H.any():
        return float(inst.p[sol.F].sum())
    sel = sol.F.copy()
    cap = c - float(inst.w[sel].sum())
    D = np.flatnonzero(sol.H)
    inD = sol.H
    # prerequisites inside D
    a = inst.arcs
    mask = inD[a[:, 0]] & inD[a[:, 1]] if inst.m else np.zeros(0, bool)
    arcsD = a[mask]
    npre = np.zeros(inst.n, dtype=np.int64)
    if arcsD.shape[0]:
        np.add.at(npre, arcsD[:, 0], 1)
    order_idx = np.argsort(arcsD[:, 1], kind="stable") if arcsD.shape[0] else np.zeros(0, np.int64)
    heads = arcsD[order_idx, 1] if arcsD.shape[0] else np.zeros(0, np.int64)
    tails = arcsD[order_idx, 0] if arcsD.shape[0] else np.zeros(0, np.int64)
    starts = np.searchsorted(heads, np.arange(inst.n + 1))
    ratio = inst.p / inst.w
    ready = set(int(i) for i in D if npre[i] == 0)
    best = float(inst.p[sel].sum())
    cur = best
    while ready:
        i = max(ready, key=lambda j: ratio[j])
        ready.discard(i)
        if inst.w[i] > cap:
            continue
        if inst.p[i] <= 0 and ratio[i] < 0:
            # taking a negative item can unlock dependents; allow it only if some
            # dependent has positive profit (cheap look-ahead)
            deps = tails[starts[i]:starts[i + 1]]
            if not np.any(inst.p[deps] > 0):
                continue
        sel[i] = True
        cap -= inst.w[i]
        cur += inst.p[i]
        best = max(best, cur)
        for j in tails[starts[i]:starts[i + 1]]:
            npre[j] -= 1
            if npre[j] == 0:
                ready.add(int(j))
    return best

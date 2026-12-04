"""Shared helpers of the MineLib experiments (minelib_screen.py, minelib_fixing.py).

* ``load``: a MineLib instance (UPIT profits, tonnage weights), scaled to
  integer data;
* ``strongest``: the strongest reduced costs over the dual optimal face, exact
  when the 64-bit C++ engine copes, otherwise valid lower bounds (enough for
  fixing) from a scaled floating-point computation.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from macroitems.fastrc import fast_reduced_costs  # noqa: E402
from macroitems.formats import read_minelib_upit  # noqa: E402

TOL = 1e-7


def safe_reduced_costs(inst, sol, engine="tree", exp=50):
    """Valid LOWER bounds on the strongest reduced costs for data that do not
    fit the exact 64-bit computation of fast_reduced_costs.

    The region values v = p - lambda_h w (Z) and -v (F, reversed graph) are
    multiplied by alpha and rounded DOWN, which keeps the feasibility condition
    of the region (closed sets have value <= 0).  Every cut changes by less than
    one unit per node of the region, so the min-cut value r' satisfies
    |r'/alpha - r| < n_region/alpha; subtracting that margin (and a float
    allowance) gives a lower bound, which is all fixing needs."""
    from macroitems.fastrc import _region, ENGINES
    eng = ENGINES[engine]
    lam = float(inst.p[sol.H].sum()) / float(inst.w[sol.H].sum())
    v = inst.p - lam * inst.w
    out = np.full(inst.n, np.nan)
    out[sol.H] = 0.0
    for mask, sign, rev in ((sol.Z, 1.0, False), (sol.F, -1.0, True)):
        if not mask.any():
            continue
        vals = sign * v[mask]
        alpha = 2.0 ** exp / max(np.abs(vals).sum(), 1.0)
        alpha = 2.0 ** np.floor(np.log2(alpha))
        full = np.zeros(inst.n)
        full[mask] = np.floor(sign * v[mask] * alpha)
        nodes, r, _ = _region(inst, mask, [int(x) for x in full], rev, eng)
        if np.any(r < 0):                      # the engine overflowed: caller retries smaller
            return None
        nreg = int(mask.sum())
        float_err = 1e-12 * np.abs(vals).sum()
        out[nodes] = r / alpha - nreg / alpha - float_err
    return out


def _sane(rc, sol):
    m = sol.Z | sol.F
    return not np.any(rc[m] < -1e-9 * np.maximum(1.0, np.abs(rc[m])))


def strongest(inst, sol, engine="tree"):
    """Exact values when the 64-bit engine copes (checked: strongest reduced
    costs are >= 0, and the engine can overflow silently); otherwise valid
    lower bounds from the scaled float computation."""
    try:
        rc = fast_reduced_costs(inst, sol, engine)
        if _sane(rc, sol):
            return rc, "exact"
    except (OverflowError, ValueError):
        pass
    for exp in (50, 44, 38):
        rc = safe_reduced_costs(inst, sol, engine, exp)
        if rc is not None:
            return np.maximum(rc, 0.0), f"float-safe-2^{exp}"
    raise RuntimeError("no sane reduced costs")


def load(stem):
    """A MineLib instance from the common stem of its files (``<stem>.blocks``,
    ``.prec``, ``.upit``, ``.cpit``), scaled to integers.  Returns (instance, scale, own capacity):
    the data are multiplied by ``scale`` and the library capacity is scaled too."""
    inst = read_minelib_upit(stem)
    inst2, scale = inst.scaled_to_integers()     # scales meta capacities too
    own = inst2.meta.get("capacity", inst2.meta.get("capacity_cpit_period"))
    return inst2, scale, (float(own) if own else None)

"""Numerical boundary cases of the exact C++ path (macroitems.fastrc):
values whose rescaling exceeds 64 bits, decimal data, empty regions,
degenerate capacities, the 2**61 guard, and concurrent first builds."""
from __future__ import annotations

import os
import random
import subprocess
import sys

import numpy as np
import pytest

from conftest import make_instance, random_small
from macroitems import canonical_path, solve_capacity
from macroitems.dual import best_reduced_costs
from macroitems.faces import minimal_tight_sets
from macroitems.fastrc import fast_reduced_costs, fast_tight_sets


def _nondegenerate(inst):
    path = canonical_path(inst)
    for h in range(1, path.q + 1):
        lo, hi = float(path.W[h - 1]), float(path.W[h])
        c = (lo + hi) / 2.0
        if lo < c < hi:
            sol = solve_capacity(inst, c)
            if not sol.degenerate and sol.H.any():
                yield sol


def _scaled(inst, k):
    return make_instance((inst.p * k).tolist(), (inst.w * k).tolist(), inst.arcs.tolist(), inst.name + "*k")


def test_rescaling_beyond_64_bits_is_exact():
    """Multiplying p and w by 2**55 multiplies the common factor G of the scaled
    values, not the values passed to the engine: the engine stays in range while
    r * G exceeds 2**63.  The result must be the original one times 2**55
    (regression: the product used to be formed in int64 and wrapped around)."""
    rng = random.Random(7)
    k = 2 ** 55
    checked = 0
    for t in range(60):
        n, p, w, arcs = random_small(rng, 9)
        inst = make_instance(p, w, arcs, f"big#{t}")
        big = _scaled(inst, k)
        for sol, solb in zip(_nondegenerate(inst), _nondegenerate(big)):
            ref = fast_reduced_costs(inst, sol, "tree")
            got = fast_reduced_costs(big, solb, "tree")
            assert np.all(np.isnan(got) == np.isnan(ref))
            m = ~np.isnan(ref)
            assert np.all(got[m] >= 0)
            assert np.allclose(got[m] / k, ref[m], rtol=1e-12, atol=0)
            checked += 1
    assert checked > 20


def test_guard_rejects_values_beyond_the_engine_range():
    inst = make_instance([3.0 * 2 ** 60, -1.0, 2.0, 5.0], [1.0, 1.0, 2.0 ** 60, 1.0], [(1, 0)])
    for sol in _nondegenerate(inst):
        try:
            got = fast_reduced_costs(inst, sol, "tree")
        except OverflowError:
            continue                              # refused: fine
        ref = best_reduced_costs(inst, sol).value  # accepted: must then be exact
        assert np.allclose(got, ref, rtol=1e-12, equal_nan=True)


def test_tight_sets_large_values_checked_before_conversion(monkeypatch):
    inst = make_instance([2.0 ** 62, 2.0 ** 62, -1.0, 7.0], [1.0, 1.0, 1.0, 2.0 ** 62], [(0, 1), (2, 1)])
    for sol in _nondegenerate(inst):
        out = fast_tight_sets(inst, sol)          # must not raise or wrap around
        if out is not None:
            nodes, Tm = out
            monkeypatch.setenv("MACROITEMS_NO_FAST", "1")      # reference: one maximum flow per item
            ref_nodes, _, ref, _ = minimal_tight_sets(inst, sol)
            monkeypatch.delenv("MACROITEMS_NO_FAST")
            assert list(nodes) == list(ref_nodes) and np.array_equal(Tm, ref)


def test_decimal_data_match_reference():
    rng = random.Random(11)
    checked = 0
    for t in range(40):
        n, p, w, arcs = random_small(rng, 8)
        inst = make_instance([x + 0.25 * (i % 3) for i, x in enumerate(p)],
                             [x + 0.125 for x in w], arcs, f"dec#{t}")
        for sol in _nondegenerate(inst):
            assert np.allclose(fast_reduced_costs(inst, sol, "tree"), best_reduced_costs(inst, sol).value,
                               atol=1e-9, equal_nan=True)
            checked += 1
    assert checked > 20


def test_empty_regions():
    """Capacity inside the first macroitem: F is empty; inside the last positive
    one with every item used: Z may be empty.  Both must work."""
    inst = make_instance([5.0, 3.0, -1.0, 4.0], [2.0, 2.0, 1.0, 4.0], [(2, 0)])
    seen_F_empty = seen_Z_empty = False
    for sol in _nondegenerate(inst):
        got = fast_reduced_costs(inst, sol, "tree")
        assert np.allclose(got, best_reduced_costs(inst, sol).value, atol=1e-9, equal_nan=True)
        seen_F_empty |= not sol.F.any()
        seen_Z_empty |= not sol.Z.any()
    assert seen_F_empty


def test_degenerate_capacity_is_refused():
    inst = make_instance([5.0, 3.0, 4.0], [2.0, 2.0, 4.0], [])
    path = canonical_path(inst)
    c = float(path.W[1])                          # a cumulative weight: degenerate
    sol = solve_capacity(inst, c)
    assert sol.degenerate or not sol.H.any()
    with pytest.raises(ValueError):
        fast_reduced_costs(inst, sol, "tree")
    assert fast_tight_sets(inst, sol) is None


def test_concurrent_first_build(tmp_path):
    """Several processes building the engine at once into an empty cache all
    succeed and load a complete library."""
    code = ("import numpy as np; from macroitems import canonical_path, solve_capacity, running_example;"
            "from macroitems.fastrc import fast_reduced_costs;"
            "i = running_example(); s = solve_capacity(i, 4.0); print(np.nansum(fast_reduced_costs(i, s, 'tree')))")
    env = dict(os.environ, MACROITEMS_CPP=str(tmp_path))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env["PYTHONPATH"] = root + os.pathsep + env.get("PYTHONPATH", "")
    procs = [subprocess.Popen([sys.executable, "-c", code], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) for _ in range(4)]
    outs = [p.communicate(timeout=300) for p in procs]
    assert all(p.returncode == 0 for p in procs), [o[1] for o in outs]
    assert len({o[0] for o in outs}) == 1
    leftovers = [f for d, _, fs in os.walk(tmp_path) for f in fs if f.endswith((".so", ".o")) and f != "librc.so"]
    assert not leftovers

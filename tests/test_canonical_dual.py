"""The canonical dual point of Corollary cor:canonical, checked against its
definition: for every canonical macroitem I_r a nonnegative flow on the arcs
inside I_r with divergence p_i - lambda_r w_i, zero on the arcs between
different macroitems, lambda = lambda_h, mu_i = w_i (lambda_r - lambda_h) for
r < h and 0 otherwise; and the point is dual optimal."""
import random
from fractions import Fraction as Fr

import numpy as np
import pytest

from conftest import make_instance, random_small
from macroitems import canonical_dual, canonical_path, solve_capacity
from macroitems.instance import running_example


def test_running_example_canonical_point():
    """Section 2 of the paper: at c = 4, alpha_63 = 3, alpha_74 = 3,
    alpha_87 = 2 (the flows inside I_1 and I_3), mu_3 = mu_6 = 1/2, value 7."""
    inst = running_example()
    d = canonical_dual(inst, solve_capacity(inst, 4.0), 4.0)
    flows = {(int(i) + 1, int(j) + 1): a for (i, j), a in zip(inst.arcs, d.alpha)}
    assert flows[(6, 3)] == 3.0 and flows[(7, 4)] == 3.0 and flows[(8, 7)] == 2.0
    assert flows[(5, 1)] + flows[(5, 2)] == 3.0          # inside I_2: item 5 sends p_5 - 1.5 w_5 = 3
    assert flows[(5, 6)] == flows[(7, 3)] == flows[(8, 5)] == flows[(8, 6)] == 0.0   # between macroitems
    assert d.mu.tolist() == [0, 0, 0.5, 0, 0, 0.5, 0, 0]
    assert d.lam == 1.5 and d.value == 7.0 and d.feasible


def test_canonical_point_matches_its_definition():
    rng = random.Random(20261204)
    checked = 0
    for t in range(150):
        n, p, w, arcs = random_small(rng, 8)
        inst = make_instance(p, w, arcs, f"cd#{t}")
        path = canonical_path(inst)
        lev = path.level_of_item(n)
        lam = [Fr(int(inst.p[I].sum()), int(inst.w[I].sum())) for I in path.macroitems]
        for h in range(1, path.q + 1):
            c = float(path.W[h - 1] + path.W[h]) / 2.0
            if not path.W[h - 1] < c < path.W[h]:
                continue
            sol = solve_capacity(inst, c)
            if sol.degenerate:
                continue
            d = canonical_dual(inst, sol, c, path)
            assert d.feasible
            assert d.value == pytest.approx(sol.value, abs=1e-9)          # dual optimal: no gap
            assert d.lam == pytest.approx(float(lam[h - 1]), abs=1e-12)
            div = np.zeros(n)
            for (i, j), a in zip(arcs, d.alpha):
                assert a >= -1e-12
                if lev[i] != lev[j]:
                    assert a == 0.0                                       # no flow between macroitems
                div[i] += a
                div[j] -= a
            for i in range(n):
                r = lev[i]
                assert div[i] == pytest.approx(float(p[i] - lam[r - 1] * w[i]), abs=1e-9)
                mu = w[i] * (lam[r - 1] - lam[h - 1]) if r < h else 0
                assert d.mu[i] == pytest.approx(float(mu), abs=1e-12)
            checked += 1
    assert checked > 100

"""Statements of the paper that had no test of their own, checked by enumeration.

* Proposition prop:K (A empty): the dual optimum is unique, mu*_i = (p_i - lambda_h w_i)^+,
  the primal face has dimension |H| - 1, and every feasible integer solution that
  contains some i in Z, or omits some i in F, has value <= z(c) - w_i |p_i/w_i - lambda_h|.
* Identity eq:rc-identity: for the canonical dual optimum and points x of P with
  w'x <= c, z(c) - p'x = lambda_h (c - w'x) + sum_F mu_i (1 - x_i)
  + sum_A alpha_ij (x_j - x_i) + sum_Z s_i x_i, with four nonnegative terms.
* Corollary cor:dualunique: the dual optimum is unique iff A(F) = A(Z) = empty and
  H_0 = (H, A(H) minus E_0) is a forest, E_0 being the arcs entering a tight subset of H.
"""
import itertools
import random
from fractions import Fraction as Fr

import numpy as np
import pytest

from bruteforce import all_closures
from conftest import make_instance, random_small
from macroitems import canonical_dual, canonical_path, solve_capacity


def _capacities(path):
    for h in range(1, path.q + 1):
        lo, hi = float(path.W[h - 1]), float(path.W[h])
        c = (lo + hi) / 2.0
        if lo < c < hi:
            yield h, c


def _regions(sol):
    return (set(np.flatnonzero(m).tolist()) for m in (sol.F, sol.H, sol.Z))


def test_knapsack_case_prop_K():
    from lpfaces import dual_face_dimension_lp, primal_face_dimension_lp
    rng = random.Random(31)
    checked = 0
    for t in range(60):
        n = rng.randint(1, 7)
        p = [rng.choice([-2, 0, 1, 2, 3, 3, 5, 6]) for _ in range(n)]
        w = [rng.choice([1, 1, 2, 3]) for _ in range(n)]
        inst = make_instance(p, w, [], f"K#{t}")
        path = canonical_path(inst)
        for h, c in _capacities(path):
            sol = solve_capacity(inst, c)
            if sol.degenerate:
                continue
            F, H, Z = _regions(sol)
            lam = sum(Fr(p[i]) for i in H) / sum(Fr(w[i]) for i in H)
            z = sum(Fr(p[i]) for i in F) + lam * (Fr(c) - sum(Fr(w[i]) for i in F))
            assert float(z) == pytest.approx(sol.value, abs=1e-9)
            d = canonical_dual(inst, sol, c, path)
            for i in range(n):
                assert d.mu[i] == pytest.approx(float(max(Fr(p[i]) - lam * w[i], Fr(0))), abs=1e-12)
            assert dual_face_dimension_lp(n, p, w, [], c, sol.value) == 0
            assert primal_face_dimension_lp(n, p, w, [], c, sol.value) == len(H) - 1
            for S in itertools.chain.from_iterable(itertools.combinations(range(n), k) for k in range(n + 1)):
                if sum(w[i] for i in S) > c:
                    continue
                val = sum(Fr(p[i]) for i in S)
                for i in (set(S) & Z) | (F - set(S)):
                    assert val <= z - w[i] * abs(Fr(p[i], w[i]) - lam), (t, S, i)
            checked += 1
    assert checked > 60


def test_reduced_cost_identity():
    rng = random.Random(37)
    checked = 0
    for t in range(80):
        n, p, w, arcs = random_small(rng, 7)
        inst = make_instance(p, w, arcs, f"id#{t}")
        path = canonical_path(inst)
        closures = all_closures(n, arcs)
        for h, c in _capacities(path):
            sol = solve_capacity(inst, c)
            if sol.degenerate:
                continue
            F, H, Z = _regions(sol)
            d = canonical_dual(inst, sol, c, path)
            pv, wv = np.asarray(p, float), np.asarray(w, float)
            div = np.zeros(n)
            for (i, j), a in zip(arcs, d.alpha):
                div[i] += a
                div[j] -= a
            s = wv * d.lam + d.mu + div - pv
            assert np.all(s >= -1e-9) and np.allclose(s[list(F | H)], 0.0, atol=1e-9)
            feas = [S for S in closures if sum(w[i] for i in S) <= c]
            for _ in range(6):        # convex combinations of feasible closures lie in P with w'x <= c
                k = rng.randint(1, min(3, len(feas)))
                coef = np.array([rng.random() for _ in range(k)])
                coef /= coef.sum()
                x = np.zeros(n)
                for a_, S in zip(coef, rng.sample(feas, k)):
                    x[list(S)] += a_
                terms = (d.lam * (c - wv @ x),
                         sum(d.mu[i] * (1 - x[i]) for i in F),
                         sum(a * (x[j] - x[i]) for (i, j), a in zip(arcs, d.alpha)),
                         sum(s[i] * x[i] for i in Z))
                assert sol.value - pv @ x == pytest.approx(sum(terms), abs=1e-9)
                assert min(terms) >= -1e-9
            checked += 1
    assert checked > 100


@pytest.mark.slow
def test_dual_uniqueness_cor_dualunique():
    from lpfaces import dual_face_dimension_lp
    rng = random.Random(41)
    unique = nonunique = 0
    for t in range(150):
        n, p, w, arcs = random_small(rng, 6)
        inst = make_instance(p, w, arcs, f"du#{t}")
        path = canonical_path(inst)
        closures = all_closures(n, arcs)
        lev = path.level_of_item(n)
        for h, c in _capacities(path):
            sol = solve_capacity(inst, c)
            if sol.degenerate:
                continue
            F, H, Z = _regions(sol)
            lam = sum(Fr(p[i]) for i in H) / sum(Fr(w[i]) for i in H)
            Mprev = {i for i in range(n) if lev[i] < h}
            # tight subsets L of H: M_{h-1} + L is a closure of the same lambda_h-value as M_h
            tight = [set(S) - Mprev for S in closures
                     if Mprev <= set(S) <= Mprev | H
                     and sum(Fr(p[i]) - lam * w[i] for i in set(S) - Mprev) == 0]
            AH = [(i, j) for (i, j) in arcs if i in H and j in H]
            E0 = {(i, j) for (i, j) in AH if any(j in L and i not in L for L in tight)}
            H0 = [e for e in AH if e not in E0]
            comp = {i: i for i in H}

            def find(i):
                while comp[i] != i:
                    i = comp[i]
                return i
            forest = True
            for (i, j) in H0:
                a, b = find(i), find(j)
                forest &= a != b
                comp[a] = b
            inner = any((i in F and j in F) or (i in Z and j in Z) for (i, j) in arcs)
            dim = dual_face_dimension_lp(n, p, w, arcs, c, sol.value)
            assert (dim == 0) == (not inner and forest), (t, p, w, arcs, c, dim)
            unique += dim == 0
            nonunique += dim > 0
    assert unique > 20 and nonunique > 20

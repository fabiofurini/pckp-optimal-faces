"""Certified reduced-cost fixing (macroitems.fixing) against exact enumeration.

For tiny random instances every closure is enumerated in rational arithmetic:
* the strongest reduced costs are computed from their definition (Proposition
  prop:reduced): s*_i = min{-b(C): i in C, C closed in (Z, A(Z))} on Z and
  mu*_i = min{b(T): i in T, T co-closed in (F, A(F))} on F;
* full, selective and threshold fixing return exactly {i : s*_i > Delta}, for lower
  bounds that put Delta on and around these values (strict inequality);
* the ordinary (canonical) fixing set is contained in it;
* no feasible solution of value >= LB is cut off;
* with the values forced through the rounding shift, every fixing is still valid.
"""
import itertools
import random
from fractions import Fraction as Fr

import numpy as np
import pytest

import macroitems.fixing as fx
from bruteforce import all_closures
from conftest import make_instance, random_small
from macroitems import canonical_path, solution_from_path
from macroitems.instance import Instance
from macroitems.fixing import exact_heuristic, exact_lp_value, fix_variables

METHODS = ("full", "selective", "threshold")


def _strongest(n, p, w, arcs, F, Z, lam):
    """s*_i (Z) and mu*_i (F) by enumeration of the subsets of each region."""
    out = {}
    for region, sign in ((Z, 1), (F, -1)):
        items = sorted(region)
        inner = [(i, j) for (i, j) in arcs if i in region and j in region]
        for bits in range(1, 1 << len(items)):
            S = {items[k] for k in range(len(items)) if bits >> k & 1}
            if sign == 1:      # closed: i in S requires j in S
                ok = all(j in S for (i, j) in inner if i in S)
            else:              # co-closed: j in S and i requires j imply i in S
                ok = all(i in S for (i, j) in inner if j in S)
            if not ok:
                continue
            val = -sign * sum(Fr(p[i]) - lam * w[i] for i in S)
            for i in S:
                out[i] = min(out.get(i, val), val)
    return out


def _cases(seed, count):
    rng = random.Random(seed)
    for t in range(count):
        n, p, w, arcs = random_small(rng, 8)
        inst = make_instance(p, w, arcs, f"fix#{t}")
        path = canonical_path(inst)
        for h in range(1, path.q + 1):
            c = int(path.W[h - 1] + path.W[h]) // 2      # integer capacity strictly inside I_h
            if not path.W[h - 1] < c < path.W[h]:
                continue
            sol = solution_from_path(inst, path, c)
            if sol.degenerate:
                continue
            yield n, p, w, arcs, inst, path, c, sol


def test_fixing_sets_against_enumeration():
    checked = boundary = 0
    for n, p, w, arcs, inst, path, c, sol in _cases(20261204, 150):
        F, H, Z = (set(np.flatnonzero(m).tolist()) for m in (sol.F, sol.H, sol.Z))
        lam = sum(Fr(p[i]) for i in H) / sum(Fr(w[i]) for i in H)
        zlp = exact_lp_value(inst, sol, c)
        star = _strongest(n, p, w, arcs, F, Z, lam)
        closures = [S for S in all_closures(n, arcs) if sum(w[i] for i in S) <= c]
        opt = max(sum(Fr(p[i]) for i in S) for S in closures)
        heur, _ = exact_heuristic(inst, path, c)
        assert heur <= opt
        deltas = {zlp - heur, zlp - opt} | set(star.values()) | {v + Fr(1, 7) for v in star.values()}
        deltas = {d for d in deltas if 0 <= d <= zlp - min(heur, opt) + 1}
        for delta in sorted(deltas):
            lb = zlp - delta
            want = {i for i, v in star.items() if v > delta}
            got = {}
            for m in METHODS + ("rc",):
                r = fix_variables(inst, path, c, lb, m)
                got[m] = set(np.flatnonzero(r.fixed0 | r.fixed1).tolist())
                assert r.exact
                # the guarantee itself: every feasible solution of value >= LB survives
                for S in closures:
                    if sum(Fr(p[i]) for i in S) >= lb:
                        assert not (S & set(np.flatnonzero(r.fixed0).tolist())), (m, S)
                        assert set(np.flatnonzero(r.fixed1).tolist()) <= S, (m, S)
            for m in METHODS:
                assert got[m] == want, (m, delta, got[m], want)
            assert got["rc"] <= want
            boundary += any(v == delta for v in star.values())
        checked += 1
    assert checked > 80 and boundary > 50


def test_selective_and_threshold_do_less_work():
    """Selective and threshold modes never run more maximum flows than full, and on
    random instances they do skip items, propagate and stop early."""
    early = propagated = skipped = 0
    for n, p, w, arcs, inst, path, c, sol in itertools.islice(_cases(5, 300), 400):
        heur, _ = exact_heuristic(inst, path, c)
        r = {m: fix_variables(inst, path, c, heur, m) for m in METHODS}
        assert r["threshold"].stats["runs"] <= r["selective"].stats["runs"] <= r["full"].stats["runs"]
        early += r["threshold"].stats["early"]
        propagated += r["selective"].by_propagation
        skipped += r["full"].stats["runs"] - r["selective"].stats["runs"]
    assert early > 0 and propagated > 0 and skipped > 0


@pytest.mark.parametrize("bits", [2, 4, 6])
def test_rounded_values_give_valid_fixing(monkeypatch, bits):
    """Forcing the rounding shift (sum |values| >= 2^bits): fewer items may be fixed,
    but every fixing is still implied by the exact strongest reduced costs."""
    monkeypatch.setattr(fx, "_BITS", bits)
    shifted = 0
    for n, p, w, arcs, inst, path, c, sol in itertools.islice(_cases(7, 120), 150):
        heur, _ = exact_heuristic(inst, path, c)
        zlp = exact_lp_value(inst, sol, c)
        for lb in (heur, (heur + zlp) / 2):
            monkeypatch.setattr(fx, "_BITS", 200)
            exact = fix_variables(inst, path, c, lb, "full")
            monkeypatch.setattr(fx, "_BITS", bits)
            for m in METHODS:
                r = fix_variables(inst, path, c, lb, m)
                shifted += not r.exact
                assert not np.any(r.fixed0 & ~exact.fixed0) and not np.any(r.fixed1 & ~exact.fixed1), m
    assert shifted > 0


def test_128_bit_engine_matches_64_bit_engine():
    """The strongest reduced costs of the 128-bit engine (mode full) equal those of
    the 64-bit tree engine of fast_reduced_costs."""
    from macroitems.fastrc import fast_reduced_costs
    for n, p, w, arcs, inst, path, c, sol in itertools.islice(_cases(11, 80), 120):
        r = fix_variables(inst, path, c, exact_lp_value(inst, sol, c), "full")
        ref = fast_reduced_costs(inst, sol, "tree")
        for name, mask in (("Z", sol.Z), ("F", sol.F)):
            if not mask.any():
                continue
            nodes, out, unit, shift = r.stats["values"][name]
            assert shift == 0
            assert np.allclose([float(x * unit) for x in out], ref[nodes], rtol=1e-12, atol=1e-12)


def test_canonical_dual_certificate():
    """exact_canonical_path accepts every canonical path unchanged (exact ratios strictly
    decreasing, one feasible flow per macroitem), and repairs a sequence that merged two
    breakpoints or put them in the wrong order; certify_canonical_dual rejects both."""
    from macroitems.fixing import certify_canonical_dual, exact_canonical_path
    from macroitems.path import MacroitemPath
    for n, p, w, arcs, inst, path, c, sol in itertools.islice(_cases(13, 60), 80):
        out, lam, rep = exact_canonical_path(inst, path)
        assert out is path and rep["failed"] == rep["merged"] == 0
        assert certify_canonical_dual(inst, path) == lam == [
            sum(Fr(p[i]) for i in I.tolist()) / sum(Fr(w[i]) for i in I.tolist()) for I in path.macroitems]
    for macro in ([[0, 1]], [[0], [1]]):       # item 0 requires item 1, ratios 1 and 3
        inst = make_instance([1, 3], [1, 1], [(0, 1)], "bad")
        bad = MacroitemPath([np.array(I) for I in macro], np.zeros(len(macro)), np.zeros(len(macro) + 1),
                            np.zeros(len(macro) + 1), 0, 0.0, "test")
        with pytest.raises(ValueError, match="not certified"):
            certify_canonical_dual(inst, bad)
        out, lam, rep = exact_canonical_path(inst, bad)
        assert [I.tolist() for I in out.macroitems] == [[1], [0]] and lam == [3, 1]
        assert out.P.tolist() == [0, 3, 4] and out.W.tolist() == [0, 1, 2]


def test_repair_of_a_merged_path():
    """Merging two consecutive macroitems of a canonical path (what a loose tolerance
    does) is detected and undone exactly, and the fixing sets are unchanged."""
    from macroitems.fixing import exact_canonical_path
    from macroitems.path import MacroitemPath
    done = 0
    for n, p, w, arcs, inst, path, c, sol in itertools.islice(_cases(17, 200), 200):
        if path.k < 3:
            continue
        M = [I.tolist() for I in path.macroitems]
        r = len(M) // 2
        merged = M[:r - 1] + [M[r - 1] + M[r]] + M[r + 1:]
        bad = MacroitemPath([np.array(sorted(I)) for I in merged], np.zeros(len(merged)),
                            np.zeros(len(merged) + 1), np.zeros(len(merged) + 1), 0, 0.0, "test")
        inst2 = make_instance(p, w, arcs, "merged")
        out, lam, rep = exact_canonical_path(inst2, bad)
        assert rep["failed"] + rep["merged"] >= 1
        assert [I.tolist() for I in out.macroitems] == [sorted(I) for I in M]
        heur, _ = exact_heuristic(inst, path, c)
        a = fix_variables(inst, path, c, heur, "full")
        b = fix_variables(inst2, bad, c, heur, "full")
        assert np.array_equal(a.fixed0, b.fixed0) and np.array_equal(a.fixed1, b.fixed1)
        done += 1
    assert done > 20


def test_split_matches_induced_and_path_is_unchanged():
    """Instance.split gives exactly the two induced sub-instances (same item and arc
    order), and the bisection that uses it returns the nested maximal closures."""
    rng = np.random.default_rng(7)
    for _ in range(20):
        n = int(rng.integers(6, 40))
        arcs = np.array([(i, j) for i in range(n) for j in range(i) if rng.random() < 0.15], dtype=np.int64).reshape(-1, 2)
        inst = Instance(rng.integers(-9, 10, n).astype(float), rng.integers(1, 6, n).astype(float), arcs)
        mask = rng.random(n) < 0.5
        for part, nodes in zip(inst.split(mask), (np.flatnonzero(mask), np.flatnonzero(~mask))):
            ref, _ = inst.induced(nodes)
            assert np.array_equal(part.p, ref.p) and np.array_equal(part.w, ref.w)
            assert np.array_equal(part.arcs, ref.arcs)
        path = canonical_path(inst)
        assert np.array_equal(np.sort(np.concatenate(path.macroitems)), np.arange(n))
        assert np.all(np.diff(path.ratios) < 0)
        d = canonical_path(inst, method="dinkelbach")       # independent method, same sequence
        assert len(d.macroitems) == path.k
        assert all(np.array_equal(a, b) for a, b in zip(path.macroitems, d.macroitems))

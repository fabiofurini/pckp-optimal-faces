[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · **C++ engine**

# The incremental maximum-flow engine for the strongest reduced costs

`macroitems/cpp/rc_engine.cpp` computes, for every item of one region, the strongest
reduced cost over the dual optimal face (`prop:reduced` in the paper):

- s\*_i = min { λ_h w(C) − p(C) : i ∈ C ⊆ Z, C closed in (Z, A(Z)) } for i ∈ Z;
- μ\*_i = min { p(T) − λ_h w(T) : i ∈ T ⊆ F, T co-closed in (F, A(F)) } for i ∈ F.

It is called from Python by `macroitems/fastrc.py:fast_reduced_costs`. The
reference implementation is `macroitems/dual.py:best_reduced_costs`, which
solves one maximum-closure problem per item. `tests/test_fastrc.py` checks that
every engine returns the same values as the reference
(`test_engines_match_reference`, `test_decimal_data_are_scaled_exactly`).

## The residual-network argument

With b_i = p_i − λ_h w_i, both quantities have the form

    out[i] = min { −val(C) : C closed, i ∈ C }

on a digraph whose arcs (u, v) mean "u ∈ C implies v ∈ C":
- on Z: the arcs of A(Z), with val = b;
- on F: the arcs of A(F) reversed, with val = −b. A co-closed set of F is a
  closed set of the reversed graph.

By `prop:regions`(a) and (c), val(C) < 0 for every nonempty closed C, so the
maximum closure is empty.

`rc_region` builds Picard's network:
- an arc s → v of capacity val_v for every v with val_v > 0;
- an arc v → t of capacity −val_v for every v with val_v < 0;
- an arc u → v of capacity `INF = Σ|val| + 1` for every closure arc.

Because the maximum closure is empty, a maximum flow f0 saturates every source
arc: its value is Σ_{val>0} val. The code computes f0 with Dinic's algorithm and
returns −1 if f0 does not saturate the source arcs, that is, if the hypothesis
fails.

Forcing i into the closure amounts to an infinite arc s → i. The new
maximum-flow value minus that of f0 is exactly out[i]. This difference is the
largest flow that can be added from i to t in the residual network of f0,
without passing through s.

Hence one maximum flow is computed once, and each item then needs only an
*additional* flow from i to the sink. The additional flow never exceeds the upper
bound −val(cl(i)), where cl(i) is the closure of i (i and all its direct and
indirect prerequisites in the region). The code computes cl(i) by a depth-first
search.

## Engines

The engine is chosen by the `engine` argument of `fast_reduced_costs`, mapped
in `fastrc.ENGINES = {"cold": 0, "warm": 1, "goldberg": 2, "sap": 3, "tree": 4}`.
The default is `"warm"`. The experiments use `"tree"`
(`experiments/literature_fixing.py`, `bb_fixing.py`, and
`minelib_common.strongest`, whose default engine is `"tree"`).
`experiments/rc_timing.py` times `cold`, `warm`, `sap` and `tree`, and checks that
they return the same values.

| engine | what it does per item |
|---|---|
| `cold` (0) | The baseline: one maximum-closure problem per item, solved from scratch. The network has an extra arc s → i of capacity 0 for every item. For each i, every capacity is reset, that arc is set to `INF` and Dinic's algorithm is run from s to t. out[i] = (flow value) − f0. |
| `warm` (1) | f0 is computed once. For each i: Dinic's algorithm from i to t in the residual network of f0, with s blocked and the flow limited to −val(cl(i)). Every arc it changes is logged and restored afterwards (`Dinic::begin_log`, `Dinic::undo`), so the cost depends only on the part of the network that the search explores. |
| `sap` (3) | f0 by Dinic's algorithm, then the **exact distance labels** to t in the residual network, computed once by one backward breadth-first search from t (`Sap::exact_labels`, s excluded). Each item runs the **shortest augmenting path** method from these labels (`Sap::run`): it advances along admissible arcs (d(u) = d(v) + 1, never into s) and relabels when stuck. It stops when the flow reaches the limit or when a relabel empties a distance level (**gap rule**: no node above that level can reach t any more). Every capacity, label and label count it changes is logged and restored (`Sap::undo_to`), so every item starts from the same base labels. The items are processed with requirers before their prerequisites. The limit is min(−val(cl(i)), out[k] for every item k that directly requires i), because every closed set containing k contains i. |
| `tree` (4) | As `sap`, but the items are visited along a **tree of prerequisites**. The parent of an item is one of its direct prerequisites. Among them the code takes the one deepest in the tree built so far; the comment in the code speaks of "the prerequisite with the largest closure", but the selection uses the depth. Forcing an item forces its parent, so the tree is searched depth first and the changes made for an item are **kept** (`Sap::run(..., keep=true)`) while its descendants are processed. For a child k of item u: out[k] = out[u] + (additional flow from k, limited to −val(cl(k)) − out[u]). The changes are undone when the search returns from k (`undo_to` with the marks saved before k). Each item thus pays only for the flow added on top of its parent. |
| `goldberg` (2) | One maximum flow per item from scratch with Goldberg's preflow code. It needs `macroitems/cpp/third_party/flow_s.c`, a third-party file that is **not shipped** with this repository. Without it the library is compiled without `-DWITH_GOLDBERG`, `rc_region` returns −2 for this engine, and `fast_reduced_costs` raises `RuntimeError`. |

All engines return integers (in the scaled units described below). The timer of
`rc_region` writes:
- `stats[0]`: the base flow, plus the labels for `sap` and `tree`;
- `stats[1]`: the loop over the items;
- `stats[2]`: the whole call, network construction included.

`experiments/rc_timing.py` reports `stats[2]`, summed over Z and F.

### Tight subsets of H (`tight_sets`)

`macroitems/fastrc.py:fast_tight_sets` calls the second entry point of the
library, `tight_sets`. It finds the smallest tight subset of the split
macroitem H containing each item. On H the maximum closure has value 0
(`lem:tight`), so a maximum flow f0 in Picard's network of (H, A(H)) again
saturates every source arc. The function returns −1 otherwise.

If t is reachable from i in the residual network of f0 (s excluded), the only
tight subset containing i is H. Otherwise the smallest one is the set R(i) of the
nodes reachable from i. All the sets R(i) are obtained at once:
1. the strongly connected components of the residual network, by an iterative
   Kosaraju search;
2. one bitset propagation over the condensation, in reverse topological order.

The result is a dense |H| × |H| 0/1 matrix. `macroitems/faces.py:minimal_tight_sets`
uses this fast path unless the environment variable `MACROITEMS_NO_FAST` is set.
If the library cannot be built or loaded, or the data do not fit 64 bits, it
falls back to one maximum closure per item (`ClosureSolver.solve` with
`tie="min"`).

## Integer scaling (`macroitems/fastrc.py`)

The C++ code works on 64-bit integers. `fast_reduced_costs` prepares exact
integer values as follows:

1. **Integer data.** If p and w are not integers, the instance is scaled with
   `Instance.scaled_to_integers()`. This multiplies p and w by the same power
   of 10 (at most 10^9, and only if no value exceeds 2^53), so λ_h does not
   change. If the data still are not integers, a `ValueError` is raised.
2. **λ_h = P/W in lowest terms**, with P = p(H) and W = w(H) as Python integers
   divided by gcd(|P|, W).
3. **Values W·b_i = W p_i − P w_i**, exact in Python integer arithmetic.
4. **Common factor removed.** G = gcd of all |W·b_i| (over all items), and
   every value is divided by G.
5. **2^61 guard.** If Σ|W·b_i/G| ≥ 2^61, `OverflowError` is raised. Below the
   guard, `INF = Σ|val| + 1` and every capacity and flow of the network fit in
   a signed 64-bit integer.
6. **Regions.** Z is passed with these values and its arcs as they are; F with
   the values negated and its arcs reversed.
7. **Back to the original units**: out[i] · G / (W · scale), where `scale` is
   the factor of step 1.

Numerical assumptions:
- The values returned by the C++ code are exact integers.
- The conversion of step 7 is done on Python integers: r·G can exceed 2^63
  even when the inputs of the C++ code are below the guard, so it is never
  formed in `int64`. The single division by W·scale is correctly rounded, so
  each returned reduced cost is the nearest `float64` to the exact rational
  value.
- When the scaled values do not fit 64 bits (most MineLib instances),
  `fast_reduced_costs` raises `OverflowError`. Fixing then goes through
  `macroitems/fixing.py`, which runs the same tree engine in 128-bit
  arithmetic ([below](#certified-fixing-macroitemsfixingpy)). The first
  MineLib campaign (release v1.1.0) used floating-point lower bounds instead
  (`experiments/minelib_common.py:strongest`, field `rc_mode` of
  `results/minelib_fixing.jsonl`).
- `fast_tight_sets` uses the same scaling (λ_h in lowest terms; gcd over the
  values of H). If Σ|values| ≥ 2^61 it returns `None`, and the caller falls back
  to the reference method.
- The library is compiled on first use with `g++ -O3 -march=native -fPIC
  -shared` into `~/.cache/macroitems` (or `$MACROITEMS_CPP`), under a name
  derived from the SHA-256 of the source and the flags; it is rebuilt when
  either changes. A file lock and an atomic rename make concurrent first uses
  safe. `MACROITEMS_CPP_FLAGS` replaces `-O3 -march=native` (the CI uses it for
  the AddressSanitizer/UndefinedBehaviorSanitizer build).

## Certified fixing (`macroitems/fixing.py`)

`fix_variables(inst, path, c, lb, method)` returns the variables that can be
fixed at capacity c given a lower bound LB on the integer optimum: an item of
Z is fixed to 0, and an item of F to 1, when its reduced cost exceeds
Δ = z(c) − LB. Nothing is decided in floating point.

**Exact data.** Each `float` of the instance is read as the decimal number it
represents. λ_h, the values b_i = p_i − λ_h w_i, z(c), LB and Δ are exact
rationals (`fractions.Fraction`).

**Certificate of the canonical sequence.** `canonical_path` works in floating
point. `exact_canonical_path` verifies its result macroitem by macroitem with
one 128-bit maximum flow each, and repairs by exact bisection the macroitems
where a tolerance merged two breakpoints. The verified sequence gives a dual
feasible point (`cor:canonical`), so z(c) is exact.

**Methods.**

| method | what it computes |
|---|---|
| `rc` | the reduced costs of the canonical dual optimum, w_i \|λ_r − λ_h\| for i ∈ I_r |
| `full` | all the strongest reduced costs, by the tree engine |
| `selective` | the strongest reduced costs only of the items that `rc` does not fix and that no fixed item forces |
| `threshold` | as `selective`, and the flow pushed for an item stops as soon as it certifies that its strongest reduced cost exceeds Δ |

Fixing is closed under precedence: if k requires i, then s\*_k ≥ s\*_i, so
fixing x_i = 0 fixes x_k = 0, and symmetrically on F. `full`, `selective` and
`threshold` certify the same set of fixed variables, the items whose strongest
reduced cost exceeds Δ. `threshold` does so without computing these reduced
costs in full.

**128-bit engine.** `rc_tree128` in `rc_engine.cpp` is the tree engine
instantiated on `__int128`. On each region the values are scaled to coprime
integers; if their absolute sum reaches 2^120 they are divided by a power of
two and rounded down, which keeps the region feasible and turns the result
into a certified lower bound. On all the cases of the MineLib campaign no
rounding was needed and every value is exact.

Tests (`tests/test_fixing.py`): the fixing sets of the four methods against
enumeration; the 128-bit engine against the 64-bit one; forced rounding gives
valid (possibly smaller) fixing sets; the certificate accepts canonical
sequences and repairs merged ones.

## Measured times

All numbers in this section are computed from `experiments/results/rc_timing.csv`:
- the 23 instances of the PCKP benchmark, each at its own capacity (F is empty on
  all of them, so only Z is timed);
- seconds spent inside C++, base flow included;
- the minimum over 3 repetitions, except that a run longer than 5 s is not
  repeated (`rc_timing.py`);
- machine: Intel Core i5-14500T, one thread (`results/ENVIRONMENT.md`).

| engine | total over the 23 instances (s) | largest instance time (s) | median (s) |
|---|---:|---:|---:|
| `cold`: one maximum closure per item | 124.6 | 49.74 (W) | 1.62 |
| `warm` | 14.9 | 8.05 (W) | 0.067 |
| `sap` | 5.5 | 3.18 (W) | 0.038 |
| `tree` | 2.3 | 1.28 (W) | 0.008 |

The incremental engine `tree` is faster than one maximum closure per item on
every instance:
- **6 to 578 times** faster, geometric mean 60;
- 49 to 578 times on the 11 telecommunication instances;
- 6 to 89 times on the 12 mining instances.

Against `warm` it gains a factor of 2.6 to 11.8. The speed-up comes from three
sources:
- the base flow is computed once instead of once per item;
- each item explores only the part of the residual network that its additional
  flow reaches;
- along the prerequisite tree, the flow of the parent is reused instead of being
  pushed again.

`experiments/results/figures/rc_engine_speed.svg` (made by
`experiments/make_figures.py`) shows the two extreme engines per instance.

[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · [Experiments and results](experiments.md) · **Statements and tests** · [C++ engine](engine.md)

# Statements of the paper and the code that checks them

This table maps every numbered statement of the paper that has a computational
counterpart to the function that implements it and to the test that checks it.
Statements are identified by their LaTeX `\label`, which does not change when the
numbering does. The number in parentheses is the one in the current manuscript
(`main_v2.tex`, or the supplementary material when marked "suppl.").

Paths are relative to the repository root. The tests are in
`tests/test_optimal_faces.py` (`TOF`), `tests/test_running_example.py` (`TRE`)
and `tests/test_fastrc.py` (`TFR`). Unless stated otherwise, a test on "random
instances" uses the small integer instances of `tests/conftest.py:random_small`
and the random forests of `TOF:random_forest`. It checks every nondegenerate
capacity, the midpoint of each interval `(w(M_{h-1}), w(M_h))`, against an
independent computation: enumeration in rational arithmetic, an LP solved by
HiGHS, or the general minimum-cut code.

How each statement is checked:
- **direct**: a test compares the statement with an independent computation on many instances;
- **example**: only the running example (8 items) is checked, against the numbers printed in the paper;
- **indirect**: the statement is needed for a test to pass, but no test asserts it as such;
- **none**: no test.

## Section 2: formulation and canonical decomposition

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `def:closure` (Def. 1) | closure: no arc leaves C | `macroitems/closure.py:is_closure` | `TRE:test_prefixes_are_nested_closures` | example |
| `eq:u` | parametric closure value u(λ) = max over closures of p(C) − λ w(C) | `macroitems/closure.py:max_closure`, `ClosureSolver.solve` (Picard's minimum cut) | `TRE:test_value_function_u` (9 values of λ, exact rationals) | example |
| `lem:lattice` (Lemma 1) | the optimal closures form a lattice with a unique minimal and a unique maximal member | `ClosureSolver.solve(tie="min"/"max")`: minimal = reachable from s, maximal = complement of the nodes reaching t in the residual graph | `TRE:test_tie_convention_at_a_breakpoint` (λ = 3/2) | example |
| `prop:K` (Prop. 1) | knapsack case A = ∅: value, primal face, unique dual, classical reduced costs | no dedicated code (the general code with no arcs) | none. `tests/conftest.py` defines an "empty arc set" case in the fixture `degenerate_cases`, but no test uses that fixture | none |
| `thm:nested` (Thm. 1), `def:canonical` (Def. 2) | nested maximal optimal closures M_0 ⊂ … ⊂ M_k, breakpoints λ_r = ϱ(I_r), canonical sequence | `macroitems/path.py:canonical_path` (`method="bisection"`), `MacroitemPath` | `TRE:test_canonical_sequence[bisection]`, `TRE:test_cumulative_points`, `TRE:test_prefixes_are_nested_closures` | example. `MacroitemPath.check`, which tests nestedness, closed prefixes and decreasing ratios, is not called by any test. `tests/bruteforce.py:brute_canonical` is not used either |
| `thm:maxratio` (Thm. 2) | I_r is the maximum-weight optimal solution of the residual maximum-ratio problem | `canonical_path(method="dinkelbach")` | `TRE:test_canonical_sequence[dinkelbach]` | example |
| `thm:interp` (Thm. 3), `eq:value`, `eq:xc` | z(c) by interpolation; optimum x^c; regions F, H, Z | `macroitems/path.py:solution_from_path`, `solve_capacity` (Newton search), `MacroitemPath.value_function`, `LPSolution` | `TRE:test_lp_at_capacity_four`. On random instances it is needed by `TOF:test_branching_characterization_against_branch_lps`, which compares z(c) with branch LPs solved by HiGHS, and by `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face`, which fixes the dual objective to z(c) | example + indirect |
| running example, Section 2 | λ = 2, 3/2, 1; I_1 = {3,6}, I_2 = {1,2,5}, I_3 = {4,7,8}; u(λ); at c = 4: h = 2, θ = 1/2, z(4) = 7 | `macroitems/instance.py:running_example` | `TRE:test_canonical_sequence`, `test_cumulative_points`, `test_value_function_u`, `test_lp_at_capacity_four` | example. The integer optimum {1,3,6} of value 5 is not tested |

## Section 3: the optimal faces

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `lem:tight` (Lemma 2) | every relatively closed L ⊆ H has b(L) ≤ 0; the tight subsets are those with b(L) = 0 and form a lattice | `macroitems/faces.py:minimal_tight_sets`. Fast path: `macroitems/fastrc.py:fast_tight_sets` → `macroitems/cpp/rc_engine.cpp:tight_sets`, which returns −1 if the maximum closure value on H is not 0 | `TOF:test_classes_order_and_chains_against_enumeration`: `brute_tight_family` enumerates all relatively closed subsets in rational arithmetic and asserts b(L) ≤ 0 | direct |
| `prop:primalface` (Prop. 2) | description of X*(c); x = 1 on F and x = 0 on Z in every optimum | used by `macroitems/classes.py:SplitStructure.attainable` (F at 1, Z at 0) | `TOF:test_branching_characterization_against_branch_lps` checks the branches on items of F and Z against LPs | indirect |
| `lem:latticedim` (Lemma 3) | dimension of the convex hull of an intersection-closed family = number of inseparability classes | `faces.py:face_dimensions` (k0 = number of distinct smallest tight subsets) | the classes are checked by enumeration in `TOF:test_classes_order_and_chains_against_enumeration`. The dimension claim itself is not checked | none (classes: direct) |
| `thm:primaldim` (Thm. 4) | dim X*(c) = k0 − 1 | `faces.py:face_dimensions` (`dim_primal = k0 - 1`); `classes.py:split_structure` | `TOF:test_classes_order_and_chains_against_enumeration` (k0 and the classes against enumeration); `TRE:test_optimal_face_dimensions_at_capacity_four` (dim 0) | the code applies the formula: k0 is checked directly, the dimension only on the example |
| `cor:primalunique` (Cor. 1) | x^c unique iff no intermediate optimal closure; A = ∅ gives k0 = \|H\| | k0 = 1 in `face_dimensions` | `TRE:test_optimal_face_dimensions_at_capacity_four` | example |
| `lem:chains` (Lemma 4) | (a) ⪯ is a partial order, L_K is the union of the classes below K; (b) tight subsets = unions of down-sets; (c) maximal chains ↔ linear extensions | `classes.py:split_structure` (`below`), `SplitStructure.down`, `SplitStructure.count_maximal_chains`, `count_linear_extensions` | `TOF:test_classes_order_and_chains_against_enumeration`: down-sets, "tight = unions of down-sets", number of maximal chains = number of linear extensions | direct |
| `prop:chains` (suppl.) | triangulation of the primal face by the maximal chains | only the number of chains: `SplitStructure.count_maximal_chains` | `TOF:test_classes_order_and_chains_against_enumeration` (the count) | the count only; the triangulation is not tested |
| `thm:dualface` (Thm. 5) | characterization of the dual optimal face: λ = λ_h, zero flow on level-crossing arcs, region-wise divergence conditions; product structure | `macroitems/path.py:canonical_dual`: one dual optimum of this form, λ_h and region-wise flows; the face is also the basis of the reduced-cost codes | `TRE:test_dual_certificate_at_capacity_four` (feasible, value 7). The face is used as an independent LP in `TOF:dual_face_max` | example + indirect |
| `lem:feas` (Lemma 5), `lem:GH` (suppl.) | feasibility of flows with bounded or prescribed divergence | `path.py:_region_flow` (kinds `le`, `eq`, `ge`) | none | none |
| `prop:regions` (Prop. 3) | Q_F, Q_H, Q_Z nonempty; no nonempty co-closed subset of F and no nonempty closed subset of Z is tight; on H, tight = members of the tight family | `macroitems/cpp/rc_engine.cpp:rc_region` returns −1 if the base flow does not saturate every source arc, which is the hypothesis of (a) and (c); `tight_sets` checks (b) the same way | `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face` asserts s*_i > 0 and μ*_i > 0; `TFR:test_engines_match_reference` would fail on the −1 | indirect |
| `cor:canonical` (Cor. 2), `eq:canonical` | the canonical dual point: λ_h, flows of the macroitems, μ_i = w_i(λ_r − λ_h) on F | its reduced costs: `path.py:canonical_reduced_costs` and `dual.py:canonical_reduced_costs` (same formula). **`path.canonical_dual` does not compute this point** (see below) | `TRE:test_reduced_costs_at_capacity_four`; `TOF:test_running_example_reduced_costs_and_branching` (canonical row of `tab:reduced`) | example |
| `thm:dualdim` (Thm. 6) | dim D*(c) = \|A(F)\| + \|A(Z)\| + \|A(H) \ E_0\| − \|H\| + c(H_0) | `faces.py:face_dimensions` (E_0 from the smallest tight subsets, c(H_0) by `connected_components`) | `TRE:test_optimal_face_dimensions_at_capacity_four` (dim 3); `TOF:test_forest_algorithms_agree_with_minimum_cuts` checks the consistency with `prop:forestclasses`(d) | example + consistency. The formula is not compared with an independent computation of the dimension, for example the rank of the active constraints |
| `cor:dualunique` (Cor. 3), `rem:closuredual`, `rem:complementarity` | uniqueness of the dual; reading of the face as the dual of a closure problem | none | none | none |
| running example, `sec:dualexample` | k0 = 1; dim D*(4) = 3; λ = 3/2 on the face | as above | `TRE:test_optimal_face_dimensions_at_capacity_four`, `TRE:test_dual_certificate_at_capacity_four` | example. The individual flow ranges (α_63 ∈ [5/2, 7/2], the triangle `eq:triangle`) are not tested |

## Section 4: consequences for fixing and branching

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `prop:reduced` (Prop. 4), `eq:sstar`, `eq:mustar` | the largest dual slacks over the dual face are s*_i (min-cost closed subset of Z containing i) and μ*_i (min co-closed subset of F); both positive; canonical values | reference, one maximum closure per item: `macroitems/dual.py:best_reduced_costs`. Fast: `macroitems/fastrc.py:fast_reduced_costs` → `macroitems/cpp/rc_engine.cpp:rc_region` (engines `cold`, `warm`, `sap`, `tree`). Forests: `macroitems/forests.py:forest_reduced_costs` | `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face`: the maximum slack over the dual face by an LP (HiGHS), > 0, ≥ canonical. `TFR:test_engines_match_reference` (4 engines, 250 random instances); `TFR:test_decimal_data_are_scaled_exactly` | direct |
| `eq:rc-identity` and the fixing bounds of `prop:reduced` | z(c) − p·x = sum of four nonnegative terms, so an integer solution with x_i = 1, i ∈ Z, has value ≤ z(c) − s_i | `dual.py:fixable_items` (not used by the experiments, which apply the same rule inline: `experiments/literature_fixing.py`, `bb_fixing.py`, `minelib_fixing.py`) | none. No test enumerates integer solutions to check the bound | none |
| `tab:reduced` | reduced costs of the running example at c = 4 | as above | `TOF:test_running_example_reduced_costs_and_branching` (canonical and best rows); `TRE:test_reduced_costs_at_capacity_four` | example |
| Implementation paragraph (Section 6) | s*_i is the extra flow from i to the sink in the residual network of one maximum flow; exact labels, gap rule, bound −b(cl(i)), undo, prerequisite tree; tight subsets from the strongly connected components | `macroitems/cpp/rc_engine.cpp:rc_region` (engine 4 = `tree`), `tight_sets`; `macroitems/fastrc.py` (see `docs/engine.md`) | `TFR:test_engines_match_reference`. `tight_sets` is checked through `face_dimensions` and `split_structure` in the `TOF` tests, which take the fast path when the library is available | direct |
| `lem:updown` (Lemma 6) | ↓K is the smallest tight subset containing K; H \ ↑K is the largest tight subset not containing K; unions are tight | `SplitStructure.down`, `SplitStructure.up` | `TOF:test_classes_order_and_chains_against_enumeration`: ↓K against the intersection of the enumerated tight subsets containing K, ↑K against its definition, unions of down-sets tight | direct for ↓K and the unions; "H \ ↑K is the largest tight subset not containing K" is not asserted |
| `lem:patterns` (Lemma 7) | a 0/1 pattern on T ⊆ H is attainable iff A ∩ B = ∅ and w(A) ≤ c′ ≤ w(H \ B) | `SplitStructure.attainable` | through `bound_decreases` in `TOF:test_branching_characterization_against_branch_lps` | indirect (via `prop:branching`) |
| `eq:critical`, `cor:critical` (Cor. 4) | (a) branching on one item lowers the bound iff its class is critical; (b) at most one critical class; unique optimum ⇒ H critical | `SplitStructure.is_critical`, `SplitStructure.critical` | `TOF:test_branching_characterization_against_branch_lps`: every item against the two branch LPs; ≤ 1 critical class; k0 = 1 ⇒ critical | direct. "0 < x_t < 1 in every optimal solution" in (a) is not tested |
| `prop:branching` (suppl.) | U_T < z(c) iff no pattern on T is attainable | `SplitStructure.bound_decreases` | `TOF:test_branching_characterization_against_branch_lps`: every single item and every pair against the 2 or 4 branch LPs; includes the three-item example of `sec:branching` (weights 4, 4, 2, c′ = 7) and asserts that some pair lowers the bound while no single item does | direct |
| `prop:criticalchains` (suppl.) | critical class ↔ the step that adds it crosses c′ in every maximal chain | none | none | none |
| running example, `sec:branching` | at c = 4, H = {1,2,5} is critical; U_{5} = 16/3 | as above | `TOF:test_running_example_reduced_costs_and_branching` | example |

## Section 5: precedence forests

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `prop:forestrec` (Prop. 5) | rerooting recursion: f(u) and Δ(u \| v) for all nodes in O(\|V\|) | `macroitems/forests.py:forest_min_closed` | through `forest_reduced_costs` and `forest_split_structure` in `TOF:test_forest_algorithms_agree_with_minimum_cuts` | indirect (values); the running time is not tested |
| `cor:forestrc` (Cor. 5) | s*_i and μ*_i on a forest in O(n) | `forests.py:forest_reduced_costs` | `TOF:test_forest_algorithms_agree_with_minimum_cuts` (against `dual.best_reduced_costs`, 300 random forests); `TOF:test_running_example_reduced_costs_and_branching` only if the example is a forest (it is not, so that line of the test is skipped) | direct |
| `prop:forestclasses` (Prop. 6) (a)–(c) | classes = components after deleting the separable arcs (Δ(y \| x) = 0); order = reachability in the contracted forest; down/up weights; critical class in O(\|H\|) | `forests.py:forest_split_structure` | `TOF:test_forest_algorithms_agree_with_minimum_cuts`: classes, order and critical class against `classes.split_structure` | direct (the weights are computed from the order matrix, not by the recursion of (c)) |
| `prop:forestclasses` (d) | E_0 = separable arcs, c(H_0) = k0, dim D*(c) = \|A(F)\| + \|A(Z)\| | `faces.py:face_dimensions` | `TOF:test_forest_algorithms_agree_with_minimum_cuts` (`components_H0 == k0`, `dim_dual == arcs_F + arcs_Z`) | direct (consistency of two formulas) |
| hook-length count (no statement in `main_v2.tex`) | number of maximal chains on in- and out-forests | `forests.py:hook_length_count` | `TOF:test_hook_length_formula_on_forests`, `TOF:test_hook_length_up_sets_hold_only_on_in_forests` | the tests cite "Prop prop:forestclasses(e)", but `prop:forestclasses` in `main_v2.tex` has parts (a)–(d) only |

## Section 6: computational experiments

| item | implementation | tests |
|---|---|---|
| macroitem heuristic (lower bound of fixing): M_{h−1} plus a greedy fill of the split macroitem | `macroitems/stats.py:heuristic_integer` | none. Its feasibility is not checked by a test (`experiments/minelib_fixing.py` only asserts LB ≤ z(c)) |
| fixing rule s*_i > z(c) − LB (items of Z set to 0, items of F set to 1) | inline in `experiments/literature_fixing.py`, `bb_fixing.py`, `minelib_fixing.py`, `forest_fixing.py` | see `prop:reduced`. The experiment scripts check that all variants reach the same optimum (`experiments/minelib_fixing_summary.py` prints the consistency checks) |
| strongest reduced costs on MineLib | `experiments/minelib_common.py:strongest`: exact `fast_reduced_costs` when its result is sane, otherwise valid lower bounds from `safe_reduced_costs` (scaled floating-point values rounded down, minus an error margin) | none for `safe_reduced_costs`. In `minelib_fixing.jsonl` the field `rc_mode` is `exact` for p4hd and `float-safe-2^50` for kd, mclaughlin_limit, w23, zuck_large and zuck_medium |

## Note on `path.canonical_dual`

The function and its test (`TRE:test_dual_certificate_at_capacity_four`) call the
point it returns "the canonical dual". It solves one maximum flow per region,
with divergence ≤ b on F, = b on H and ≥ b on Z. That gives a dual optimum of
the form of `thm:dualface`, but not the point of `cor:canonical`, which uses the
flows of the macroitems and μ_i = w_i(λ_r − λ_h). On the running example at
c = 4 it returns α_63 = 5/2, μ_3 = 0, μ_6 = 1 and (α_74, α_87) = (2, 3/2), a vertex
of the triangle `eq:triangle`. The point of `cor:canonical` printed in
`sec:dualexample` is α_63 = 3, μ_3 = μ_6 = 1/2 and (α_74, α_87) = (3, 2). Both
points are optimal (value 7). The canonical reduced costs w_i |λ_r − λ_h| of
`cor:canonical` are computed separately by `canonical_reduced_costs`.

[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · [Experiments and results](experiments.md) · **Statements and tests** · [C++ engine](engine.md)

# Statements of the paper and the code that checks them

This table maps every numbered statement of the paper that has a computational
counterpart to the function that implements it and to the test that checks it.
Statements are identified by their LaTeX `\label`, which does not change when the
numbering does. The labels are those of manuscript v3.1, cited by release v1.1.2 (the supplementary material is a separate file, with Sections S1 on the primal face and S2 on precedence forests); "suppl." marks a statement of the supplementary material. The
numbers of the statements in the current manuscript are listed
[at the end](#numbering).

Paths are relative to the repository root. The tests are in
`tests/test_optimal_faces.py` (`TOF`), `tests/test_running_example.py` (`TRE`),
`tests/test_fastrc.py` (`TFR`), `tests/test_fixing.py` (`TFX`),
`tests/test_canonical_dual.py` (`TCD`) and `tests/test_propositions.py` (`TPR`). Unless stated otherwise, a test on "random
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

## Formulation and canonical decomposition

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `def:closure` | closure: no arc leaves C | `macroitems/closure.py:is_closure` | `TRE:test_prefixes_are_nested_closures` | example |
| `eq:u` | parametric closure value u(λ) = max over closures of p(C) − λ w(C) | `macroitems/closure.py:max_closure`, `ClosureSolver.solve` (Picard's minimum cut) | `TRE:test_value_function_u` (9 values of λ, exact rationals) | example |
| `lem:lattice` | the optimal closures form a lattice with a unique minimal and a unique maximal member | `ClosureSolver.solve(tie="min"/"max")`: minimal = reachable from s, maximal = complement of the nodes reaching t in the residual graph | `TRE:test_tie_convention_at_a_breakpoint` (λ = 3/2) | example |
| `prop:K` | knapsack case A = ∅: value, primal face, unique dual, classical reduced costs | no dedicated code (the general code with no arcs) | `TPR:test_knapsack_case_prop_K`: value, multipliers, dimensions of both faces by LPs, and the fixing bound against every feasible subset | direct |
| `thm:nested`, `def:canonical` | nested maximal optimal closures M_0 ⊂ … ⊂ M_k, breakpoints λ_r = ϱ(I_r), canonical sequence | `macroitems/path.py:canonical_path` (`method="bisection"`), `MacroitemPath` | `TRE:test_canonical_sequence[bisection]`, `TRE:test_cumulative_points`, `TRE:test_prefixes_are_nested_closures` | example. `MacroitemPath.check`, which tests nestedness, closed prefixes and decreasing ratios, is not called by any test. `tests/bruteforce.py:brute_canonical` is not used either |
| `thm:maxratio` | I_r is the maximum-weight optimal solution of the residual maximum-ratio problem | `canonical_path(method="dinkelbach")` | `TRE:test_canonical_sequence[dinkelbach]` | example |
| `thm:interp`, `eq:value`, `eq:xc` | z(c) by interpolation; optimum x^c; regions F, H, Z | `macroitems/path.py:solution_from_path`, `solve_capacity` (Newton search), `MacroitemPath.value_function`, `LPSolution` | `TRE:test_lp_at_capacity_four`. On random instances it is needed by `TOF:test_branching_characterization_against_branch_lps`, which compares z(c) with branch LPs solved by HiGHS, and by `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face`, which fixes the dual objective to z(c) | example + indirect |
| running example, `sec:macroitems` | λ = 2, 3/2, 1; I_1 = {3,6}, I_2 = {1,2,5}, I_3 = {4,7,8}; u(λ); at c = 4: h = 2, θ = 1/2, z(4) = 7 | `macroitems/instance.py:running_example` | `TRE:test_canonical_sequence`, `test_cumulative_points`, `test_value_function_u`, `test_lp_at_capacity_four` | example. The integer optimum {1,3,6} of value 5 is not tested |

## Primal and dual optimal faces

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `lem:tight` | every relatively closed L ⊆ H has b(L) ≤ 0; the tight subsets are those with b(L) = 0 and form a lattice | `macroitems/faces.py:minimal_tight_sets`. Fast path: `macroitems/fastrc.py:fast_tight_sets` → `macroitems/cpp/rc_engine.cpp:tight_sets`, which returns −1 if the maximum closure value on H is not 0 | `TOF:test_classes_order_and_chains_against_enumeration`: `brute_tight_family` enumerates all relatively closed subsets in rational arithmetic and asserts b(L) ≤ 0 | direct |
| `prop:primalface` | description of X*(c); x = 1 on F and x = 0 on Z in every optimum | used by `macroitems/classes.py:SplitStructure.attainable` (F at 1, Z at 0) | `TOF:test_branching_characterization_against_branch_lps` checks the branches on items of F and Z against LPs | indirect |
| `lem:latticedim` | dimension of the convex hull of an intersection-closed family = number of inseparability classes | `faces.py:face_dimensions` (k0 = number of distinct smallest tight subsets) | the classes are checked by enumeration in `TOF:test_classes_order_and_chains_against_enumeration`. The dimension claim itself is not checked | none (classes: direct) |
| `thm:primaldim` | dim X*(c) = k0 − 1 | `faces.py:face_dimensions` (`dim_primal = k0 - 1`); `classes.py:split_structure` | `TOF:test_classes_order_and_chains_against_enumeration` (k0 and the classes against enumeration); `TRE:test_optimal_face_dimensions_at_capacity_four` (dim 0) | the code applies the formula: k0 is checked directly, the dimension only on the example |
| `cor:primalunique` | x^c unique iff no intermediate optimal closure; A = ∅ gives k0 = \|H\| | k0 = 1 in `face_dimensions` | `TRE:test_optimal_face_dimensions_at_capacity_four` | example |
| `lem:chains` (suppl.) | (a) ⪯ is a partial order, L_K is the union of the classes below K; (b) tight subsets = unions of down-sets; (c) maximal chains ↔ linear extensions | `classes.py:split_structure` (`below`), `SplitStructure.down`, `SplitStructure.count_maximal_chains`, `count_linear_extensions` | `TOF:test_classes_order_and_chains_against_enumeration`: down-sets, "tight = unions of down-sets", number of maximal chains = number of linear extensions | direct |
| `prop:chains` (suppl.) | triangulation of the primal face by the maximal chains | only the number of chains: `SplitStructure.count_maximal_chains` | `TOF:test_classes_order_and_chains_against_enumeration` (the count) | the count only; the triangulation is not tested |
| `thm:dualface` | characterization of the dual optimal face: λ = λ_h, zero flow on level-crossing arcs, region-wise divergence conditions; product structure | `macroitems/path.py:canonical_dual`: one dual optimum of this form, λ_h and region-wise flows; the face is also the basis of the reduced-cost codes | `TRE:test_dual_certificate_at_capacity_four` (feasible, value 7). The face is used as an independent LP in `TOF:dual_face_max` | example + indirect |
| `lem:GH` | feasibility of flows with bounded or prescribed divergence | `path.py:_region_flow` (kinds `le`, `eq`, `ge`) | none | none |
| `prop:regions` | Q_F, Q_H, Q_Z nonempty; no nonempty co-closed subset of F and no nonempty closed subset of Z is tight; on H, tight = members of the tight family | `macroitems/cpp/rc_engine.cpp:rc_region` returns −1 if the base flow does not saturate every source arc, which is the hypothesis of (a) and (c); `tight_sets` checks (b) the same way | `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face` asserts s*_i > 0 and μ*_i > 0; `TFR:test_engines_match_reference` would fail on the −1 | indirect |
| `cor:canonical`, `eq:canonical` | the canonical dual point: λ_h, flows of the macroitems, μ_i = w_i(λ_r − λ_h) on F | `macroitems/path.py:canonical_dual` (one maximum flow per macroitem); its reduced costs: `path.py:canonical_reduced_costs`; exact certificate: `macroitems/fixing.py:exact_canonical_path`, `certify_canonical_dual` | `TCD:test_running_example_canonical_point` (the point printed in `sec:faceexample`); `TCD:test_canonical_point_matches_its_definition` (random instances: divergences, multipliers, feasibility, value); `TFX:test_canonical_dual_certificate`, `TFX:test_repair_of_a_merged_path`; `TRE:test_reduced_costs_at_capacity_four` | direct |
| `lem:residual` | for any flow α of Q_H, with residual digraph R_α (the arcs of A(H) and the reverse of every arc with positive flow): (a) tight subsets = closed sets of R_α; (b) classes = strongly connected components, ⪯ = reachability; (c) E_0 = arcs between different classes; (d) the weakly connected components of H_0 are the classes | `macroitems/cpp/rc_engine.cpp:tight_sets` reads the tight subsets from the strongly connected components of a residual network (see the implementation row below); `faces.py:face_dimensions` computes E_0 from the smallest tight subsets and the components of H_0, without using the lemma | in the release, indirectly: the classes and down-sets computed through `tight_sets` are compared with enumeration in `TOF:test_classes_order_and_chains_against_enumeration`; on forests `TOF:test_forest_algorithms_agree_with_minimum_cuts` asserts `components_H0 == k0`, which is (d). **Separate check, made after the frozen tests and outside the snapshot** ([`tools/check_lemma_classes.py`](../tools/check_lemma_classes.py), `python tools/check_lemma_classes.py 2000`, about a minute): a brute-force script compares, on 2000 random DAGs with 1 to 7 nodes, the classes enumerated from the tight subsets with the strongly connected components of R_α for 6320 flows α of Q_H, and checks (c) and (d); 695 instances have 1 < k0 < \|H\|; no discrepancy | indirect in the package; direct in the separate check (not the order part of (b), nor (a) as such) |
| `thm:dualdim` | dim D*(c) = \|A(F)\| + \|A(Z)\| + (\|A(H) \ E_0\| − \|H\| + k0); the bracket is dim Q_H = Σ_K (\|A(K)\| − \|K\| + 1) over the classes K | `faces.py:face_dimensions` (E_0 from the smallest tight subsets; the number of components of H_0, which equals k0 by `lem:residual`(d), by `connected_components`) | `TRE:test_optimal_face_dimensions_at_capacity_four` (dim 3); `TOF:test_forest_algorithms_agree_with_minimum_cuts` checks the consistency with `prop:forestclasses`(c). The separate check of `lem:residual` (`tools/check_lemma_classes.py`, outside the snapshot) also compares Σ_K (\|A(K)\| − \|K\| + 1) with dim Q_H computed by LPs on the same 2000 instances, with no discrepancy | example + consistency in the package; the per-class form of dim Q_H in the separate check |
| `cor:dualunique`, `rem:closuredual`, `rem:redistribution` | uniqueness of the dual; reading of the face as the dual of a closure problem; redistribution of the degeneracy between the two faces | none | `TPR:test_dual_uniqueness_cor_dualunique` (the criterion against the dimension of the dual face computed by LPs) | direct for `cor:dualunique`; none for the remarks |
| running example, `sec:faceexample` (Illustration of the optimal faces) | k0 = 1; dim D*(4) = 3; λ = 3/2 on the face | as above | `TRE:test_optimal_face_dimensions_at_capacity_four`, `TRE:test_dual_certificate_at_capacity_four` | example. The individual flow ranges (α_63 ∈ [5/2, 7/2], the triangle `eq:triangle`) are not tested |

## Strongest reduced costs and fixing

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `prop:reduced`, `eq:sstar`, `eq:mustar` | the largest dual slacks over the dual face are s*_i (min-cost closed subset of Z containing i) and μ*_i (min co-closed subset of F); both positive; canonical values | reference, one maximum closure per item: `macroitems/dual.py:best_reduced_costs`. Fast: `macroitems/fastrc.py:fast_reduced_costs` → `macroitems/cpp/rc_engine.cpp:rc_region` (engines `cold`, `warm`, `sap`, `tree`). Forests: `macroitems/forests.py:forest_reduced_costs` | `TOF:test_strongest_reduced_costs_are_maxima_over_the_dual_face`: the maximum slack over the dual face by an LP (HiGHS), > 0, ≥ canonical. `TFR:test_engines_match_reference` (4 engines, 250 random instances); `TFR:test_decimal_data_are_scaled_exactly` | direct |
| `eq:rc-identity` and the fixing bounds of `prop:reduced` | z(c) − p·x = sum of four nonnegative terms, so an integer solution with x_i = 1, i ∈ Z, has value ≤ z(c) − s_i | `macroitems/fixing.py:fix_variables` (methods `rc`, `full`, `selective`, `threshold`; see [engine](engine.md#certified-fixing-macroitemsfixingpy)) | `TPR:test_reduced_cost_identity` (the identity on convex combinations of feasible closures); `TFX:test_fixing_sets_against_enumeration` (the fixing sets of every method against the enumeration of the integer solutions) | direct |
| running example, `sec:reduced` | canonical and strongest reduced costs of the running example at c = 4 | as above | `TOF:test_running_example_reduced_costs_and_branching` (canonical and best rows); `TRE:test_reduced_costs_at_capacity_four` | example |
| implementation paragraph, `sec:implementation` | s*_i is the extra flow from i to the sink in the residual network of one maximum flow; exact labels, gap rule, bound −b(cl(i)), undo, predecessor tree; the classes, hence the tight subsets, from the strongly connected components of the residual digraph of one flow on H (`lem:residual`) | `macroitems/cpp/rc_engine.cpp:rc_region` (engine 4 = `tree`), `tight_sets`; `macroitems/fastrc.py` (see `docs/engine.md`) | `TFR:test_engines_match_reference`. `tight_sets` is checked through `face_dimensions` and `split_structure` in the `TOF` tests, which take the fast path when the library is available | direct |

## Linear-time algorithms on precedence forests

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `rem:forests`, `prop:forestrec` (suppl.) | rerooting recursion: f(u) and Δ(u \| v) for all nodes in O(\|V\|) | `macroitems/forests.py:forest_min_closed` | through `forest_reduced_costs` and `forest_split_structure` in `TOF:test_forest_algorithms_agree_with_minimum_cuts` | indirect (values). The implementation does O(\|V\|) arithmetic operations on exact rationals after sorting the nodes, so O(\|V\| log \|V\|) operations; the running time is not tested |
| `cor:forestrc` (suppl.) | s*_i and μ*_i on a forest in O(n) | `forests.py:forest_reduced_costs` | `TOF:test_forest_algorithms_agree_with_minimum_cuts` (against `dual.best_reduced_costs`, 300 random forests); `TOF:test_running_example_reduced_costs_and_branching` only if the example is a forest (it is not, so that line of the test is skipped) | direct. The O(n) of the statement counts operations once the canonical sequence is known; the implementation calls `forest_min_closed` twice (see `prop:forestrec`), and the package computes the canonical sequence with the general algorithm of `path.py`, not with the O(n log n) forest algorithm of Dose, Furini and Locatelli (arXiv:2606.22018) |
| `prop:forestclasses` (suppl.) (a), (b) | (a) classes = components after deleting the separable arcs (Δ(y \| x) = 0); (b) order = reachability in the contracted forest, down/up weights, critical class in O(\|H\|) | `forests.py:forest_split_structure` | `TOF:test_forest_algorithms_agree_with_minimum_cuts`: classes, order and critical class against `classes.split_structure` | direct. The implementation is not O(\|H\|): it builds the reachability set of every class and a dense k0 × k0 order matrix, and computes the weights w(↓K), w(↑K) from that matrix, not by the recursion of (b); time and memory O(\|H\| + k0²). The O(\|H\|) in the docstring of `forest_split_structure` (frozen) refers to the statement |
| `prop:forestclasses` (suppl.) (c) | dim D*(c) = \|A(F)\| + \|A(Z)\|: the flows on A(H) are the same in every dual optimum (E_0 = separable arcs and k0 = components of H_0 hold on any graph by `lem:residual`) | `faces.py:face_dimensions` | `TOF:test_forest_algorithms_agree_with_minimum_cuts` (`components_H0 == k0`, `dim_dual == arcs_F + arcs_Z`) | direct (consistency of two formulas) |
| hook-length count (no statement in the manuscript) | number of maximal chains on in- and out-forests | `forests.py:hook_length_count` | `TOF:test_hook_length_formula_on_forests`, `TOF:test_hook_length_up_sets_hold_only_on_in_forests` | the tests cite "Prop prop:forestclasses(e)", but `prop:forestclasses` has parts (a)–(c) only (the tests are in the frozen snapshot and are not edited here) |

## Statements of earlier versions (v2.3 and before), not in version 3 of the paper

Version 3 of the manuscript leaves out the results on branching and the
experiment on random precedence forests. The code and the tests are unchanged
and still check them; the labels below refer to the manuscript v2.3 (tag
`v1.0.0` of this repository).

| statement | what it says | implementation | tests | check |
|---|---|---|---|---|
| `lem:updown` | ↓K is the smallest tight subset containing K; H \ ↑K is the largest tight subset not containing K; unions are tight | `SplitStructure.down`, `SplitStructure.up` | `TOF:test_classes_order_and_chains_against_enumeration`: ↓K against the intersection of the enumerated tight subsets containing K, ↑K against its definition, unions of down-sets tight | direct for ↓K and the unions; "H \ ↑K is the largest tight subset not containing K" is not asserted |
| `lem:patterns` | a 0/1 pattern on T ⊆ H is attainable iff A ∩ B = ∅ and w(A) ≤ c′ ≤ w(H \ B) | `SplitStructure.attainable` | through `bound_decreases` in `TOF:test_branching_characterization_against_branch_lps` | indirect (via `prop:branching`) |
| `eq:critical`, `cor:critical` | (a) branching on one item lowers the bound iff its class is critical; (b) at most one critical class; unique optimum ⇒ H critical | `SplitStructure.is_critical`, `SplitStructure.critical` | `TOF:test_branching_characterization_against_branch_lps`: every item against the two branch LPs; ≤ 1 critical class; k0 = 1 ⇒ critical | direct. "0 < x_t < 1 in every optimal solution" in (a) is not tested |
| `prop:branching` (suppl., Branching on multiple variables) | U_T < z(c) iff no pattern on T is attainable | `SplitStructure.bound_decreases` | `TOF:test_branching_characterization_against_branch_lps`: every single item and every pair against the 2 or 4 branch LPs; includes the three-item example of `sec:branching` (weights 4, 4, 2, c′ = 7) and asserts that some pair lowers the bound while no single item does | direct |
| `prop:criticalchains` (suppl., Characterization of the critical class via maximal chains) | critical class ↔ the step that adds it crosses c′ in every maximal chain | none | none | none |
| running example, `sec:branching` | at c = 4, H = {1,2,5} is critical; U_{5} = 16/3 | as above | `TOF:test_running_example_reduced_costs_and_branching` | example |

## Computational experiments

| item | implementation | tests |
|---|---|---|
| macroitem heuristic (lower bound of fixing): M_{h−1} plus a greedy fill of the split macroitem | `macroitems/stats.py:heuristic_integer`; in exact arithmetic, `macroitems/fixing.py:exact_heuristic` (used by the MineLib campaign) | `TFX:test_fixing_sets_against_enumeration` uses `exact_heuristic` as the lower bound and checks that no solution of value ≥ LB is lost |
| fixing rule s*_i > z(c) − LB (items of Z set to 0, items of F set to 1) | MineLib campaign: `macroitems/fixing.py:fix_variables`, exact. Benchmark and forests: inline in `experiments/literature_fixing.py`, `bb_fixing.py`, `forest_fixing.py` | `TFX:test_fixing_sets_against_enumeration`, `TFX:test_selective_and_threshold_do_less_work`, `TFX:test_rounded_values_give_valid_fixing` |
| strongest reduced costs on MineLib | `fix_variables` → `rc_engine.cpp:rc_tree128` (128-bit tree engine; every value of the campaign is exact, field `exact` of `experiments/campaign/results/runs.jsonl`) | `TFX:test_128_bit_engine_matches_64_bit_engine` |
| `tab:minelib`, `tab:minelibcases` and the text of `sec:minelib` | `experiments/campaign/run.py` (one run), `run_campaign.sh`, `certify_incumbents.py`, `stats.py`, `tables.py` → `experiments/results/tables/campaign_*.tex`; the rows of `tab:minelibcases` as printed in v3.1 (with the median preprocessing time, and `*`, `**`, `--` for one, two, no solved run) by `tools/minelib_cases_table.py` → `experiments/results/tables/minelib_cases.tex` | `tools/check_tables.py` regenerates the tables from `experiments/campaign/results/runs.jsonl` and compares them with the committed ones (CI) |
| random-forest experiment (in the manuscript up to v2.3, not in v3) | `experiments/forest_fixing.py`, `forest_fixing_table.py` → `experiments/results/tables/forest_fixing*.tex` | `tools/check_tables.py` (CI) |
| PCKP benchmark numbers of `sec:benchmark` | `experiments/literature_fixing.py`, `rc_timing.py`, `bb_fixing.py`, then `literature_fixing_table.py`, `bb_table.py` | `tools/check_tables.py` (CI) |

## Checks in the package and checks made later

- **In the package (release v1.1.2).** The tests of `tests/` (`make test`,
  run by the CI), the integrity check of the frozen code
  (`tools/verify_snapshot.py`) and the regeneration of every table from the
  raw results (`tools/check_tables.py`). The tests and the library are a
  verbatim copy of the development repository
  ([`SNAPSHOT.json`](../SNAPSHOT.json)), the code that ran the experiments.
- **Made after the frozen tests.** The brute-force check of `lem:residual`
  and of the per-class form of `thm:dualdim` described above, for
  statements added to the manuscript after the experiments. The script is
  [`tools/check_lemma_classes.py`](../tools/check_lemma_classes.py), outside
  the frozen snapshot and not run by the CI; `python
  tools/check_lemma_classes.py 2000` reproduces it (2000 instances, 6320
  flows, 695 with 1 < k0 < |H|). It does not affect any result of the paper.

## Numbering

Numbers of the statements in manuscript v3.1 ("S": supplementary
material, a separate file).

| label | number | label | number |
|---|---|---|---|
| `def:closure` | Definition 1 | `def:canonical` | Definition 2 |
| `lem:lattice` | Lemma 1 | `lem:tight` | Lemma 2 |
| `lem:latticedim` | Lemma 3 | `lem:GH` | Lemma 4 |
| `lem:residual` | Lemma 5 | `lem:chains` | Lemma S1 |
| `thm:nested` | Theorem 1 | `thm:maxratio` | Theorem 2 |
| `thm:interp` | Theorem 3 | `thm:primaldim` | Theorem 4 |
| `thm:dualface` | Theorem 5 | `thm:dualdim` | Theorem 6 |
| `prop:K` | Proposition 1 | `prop:primalface` | Proposition 2 |
| `prop:regions` | Proposition 3 | `prop:reduced` | Proposition 4 |
| `prop:chains` | Proposition S1 | `prop:forestrec` | Proposition S2 |
| `prop:forestclasses` | Proposition S3 | `cor:forestrc` | Corollary S1 |
| `cor:primalunique` | Corollary 1 | `cor:canonical` | Corollary 2 |
| `cor:dualunique` | Corollary 3 | `rem:closuredual` | Remark 1 |
| `rem:redistribution` | Remark 2 | `rem:forests` | Remark 3 |
| `tab:dictionary` | Table 1 | `tab:minelib` | Table 2 |
| `tab:minelibcases` | Table A.1 (Appendix A) | | |

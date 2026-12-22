[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · **Experiments and results** · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Experiments and results

> **Version 3.2 of the paper.** The experiments of the submitted version, with
> the classical fixing techniques and the machine of each result, are described
> in [`experiments/campaign_v32/`](../experiments/campaign_v32/README.md). This
> page describes the experiments of version 3.1 (release v1.1.2).

Contents:
- [PCKP benchmark](#pckp-benchmark)
- [Random precedence forests](#random-precedence-forests)
- [MineLib fixing campaign](#minelib-fixing-campaign)

Each figure below is generated from the raw results by
[`make_figures.py`](../experiments/make_figures.py). The commands are in
[Reproducing](reproducing.md).

In every experiment, fixing sets an item of Z to 0, or an item of F to 1, when
its reduced cost exceeds z_LP − LB. Every solution of value at least LB is
kept, hence every optimal integer solution. Three kinds of reduced costs are
compared: those of the dual optimum returned by an LP solver (HiGHS), the
canonical ones (of the canonical dual optimum) and the strongest ones over the
dual optimal face.

## PCKP benchmark

The benchmark has 23 instances, each at its own capacity. For each one,
`literature_fixing.py` records:
- the regions F, H and Z;
- k₀ and the dimensions of both optimal faces;
- the integer optimum certified by Gurobi;
- the share of variables fixed by three kinds of reduced costs: those of the
  dual optimum returned by HiGHS, the canonical ones and the strongest ones.

Fixing is done twice, once with LB = the optimum and once with LB = the
macroitem heuristic.

![Share of the null region fixed on the benchmark](../experiments/results/figures/benchmark_fixing.svg)

`rc_timing.py` times the strongest reduced costs in two ways:
- `cold`: one maximum closure per item;
- `tree`: the incremental C++ engine.

For the whole benchmark, `cold` takes 125 s and `tree` 2.3 s.

![Time of the strongest reduced costs per instance](../experiments/results/figures/rc_engine_speed.svg)

In `bb_fixing.py`, Gurobi solves the full model and the model after fixing.
It runs on one thread with zero gap and seeds 1, 2 and 3. Both runs receive
the heuristic value as a cutoff.

These instances are easy for Gurobi: the median solve time is below one
second. Fixing therefore changes little here, which motivates the MineLib
experiment.

## Random precedence forests

There are 9 classes of 30 forests with n = 150, and each instance has its own
seed. Every attempt is a row of `forest_fixing.csv`, including the discarded
ones together with the reason. The lower bound of this experiment is the
greedy value of `forest_fixing.py`, not the macroitem heuristic. These results
were in the supplementary material of the paper up to version v2.3; version 3
leaves them out (the forest case remains in Section S2, without experiment).

## MineLib fixing campaign

This is the experiment of the section on MineLib instances of the paper
(Section 5.3, `sec:minelib`). Scripts, protocol and raw results are in
[`experiments/campaign/`](../experiments/campaign/). The paper summarizes the
protocol; this page gives it in full, with its
[history](#history-of-the-protocol). The paper writes ρ for the fraction
called α here.

**Instances and cases.** The ten MineLib instances of the screening, each at
the same five capacities c = ⌊α · w(M_q)⌋ with α ∈ {0.05, 0.10, 0.25, 0.50,
0.75}, where w(M_q) is the weight of the optimal closure without capacity: 50
cases ([`cases.tsv`](../experiments/campaign/cases.tsv)). Profits are the UPIT
block values and weights are the block tonnages. The tables of the paper
report the eight instances with more than 10 000 blocks (40 cases); the tables
here report all ten.

**Configurations.**

| | fixing | lower bound |
|---|---|---|
| `BASE` | none | |
| `RC-H` | canonical reduced costs | macroitem heuristic |
| `BEST-H` | strongest reduced costs (`threshold`) | macroitem heuristic |
| `RC-S` | canonical reduced costs | Strong LB |
| `BEST-S` | strongest reduced costs (`threshold`) | Strong LB |

The Strong LB of a case is the best incumbent of its `BASE`, `RC-H` and
`BEST-H` runs, checked in exact arithmetic
([`certify_incumbents.py`](../experiments/campaign/certify_incumbents.py),
[`strong_lb.tsv`](../experiments/campaign/results/strong_lb.tsv)). The
candidates are the final solutions of these nine runs and the solution of the
heuristic; each is rounded to 0/1 and checked in exact arithmetic (every
precedence, the capacity, the value), and the largest certified value is
used. It stands for an idealized setting: the bound is supplied externally,
as by a better primal heuristic, and the time needed to find it is not
charged to the runs. On the 40 cases of the paper it comes from a run in 39
cases; the earliest time at which a run held a solution of that value has
median 16.6 s, is at most 60 s in 25 cases and exceeds 600 s in 5, with a
maximum of 1574 s. In the remaining case (`mclaughlin_limit`, α = 0.05) it is
the heuristic solution itself.

**Protocol** ([`config.json`](../experiments/campaign/config.json)). Gurobi
13.0.3 on one thread, zero gap (`MIPGap = 0`), 6 GB of memory (`MemLimit`),
nodes written to disk beyond 0.5 GB (`NodefileStart = 0.5`), every other
parameter at its default value; seeds 1, 2 and 3; no start solution and no
cutoff, so the lower bound enters only through the fixing. The budget of
1800 s is end to end: canonical sequence, its exact certificate, heuristic,
reduced costs, model construction and Gurobi (`TimeLimit` is the budget left
when Gurobi starts). At most six runs at a time, three on `mclaughlin_limit`;
a run starts only when 8 GB of memory are free
([machines and versions](../experiments/results/ENVIRONMENT.md)). Every fixing
decision is certified in exact arithmetic
([details](engine.md#certified-fixing-macroitemsfixingpy)).

**Runs.** 50 cases × 5 configurations × 3 seeds = 750 runs. A fixing
configuration that fixes nothing has the model of `BASE`: its preprocessing is
measured, Gurobi is not run again, and its outcome is that of the `BASE` run
of the same seed shifted by the preprocessing time P
(`status: derived` in [`runs.jsonl`](../experiments/campaign/results/runs.jsonl)):
solved at P + T if `BASE` was solved at time T and P + T ≤ 1800 s; at the
memory limit if `BASE` reached it at time T and P + T ≤ 1800 s; otherwise at
the time limit, with the incumbent and the bound that `BASE` held at time
1800 − P, read on its recorded trajectory.
Of the 750 runs, 552 were executed and 198 reconstructed; no run failed
([counts per configuration](../experiments/results/tables/campaign_tables.md#runs-executed-and-reconstructed)).
On the 40 cases of the paper, 138 of the 480 runs with fixing are
reconstructed: 90 of `RC-H`, 3 of `BEST-H`, 45 of `RC-S` and none of `BEST-S`.

**Aggregation** ([`stats.py`](../experiments/campaign/stats.py)). A run is
solved or unsolved (time limit or memory limit; the raw results keep the
two apart). The time of a case is the median over the three seeds, unsolved
runs last. Times are aggregated by the shifted geometric mean (shift 10 s)
over all cases; an unsolved run counts 1800 s, which is a penalty and not the
time it consumed. No case is excluded because of its outcome. A case is easy
if `BASE` solves it within 10 s with every seed (5 of the 40 cases of the
paper): there fixing cannot matter. Easy cases are in all the tables; the
paper also gives the speedup without them (2.82 for `BEST-H` on the other 35
cases). The largest speedup quoted in the paper is taken over the runs
solved by both `BASE` and the configuration.

**Results.**

The eight instances of the tables of the paper (40 cases, 120 runs per
configuration):

| configuration | fixed % | preprocessing (s) | solved runs | SGM (s) | speedup |
|---|---|---|---|---|---|
| `BASE` | | | 84 | 198.6 | 1.00 |
| `RC-H` | 5.1 | 6.2 | 82 | 217.8 | 0.91 |
| `BEST-H` | 54.0 | 12.0 | 95 | 83.4 | 2.38 |
| `RC-S` (Strong LB) | 47.6 | 6.3 | 91 | 112.0 | 1.77 |
| `BEST-S` (Strong LB) | 77.5 | 8.3 | 97 | 57.5 | 3.46 |

On all ten instances (50 cases, 150 runs per configuration) the speedups are
0.92, 2.22, 1.65 and 3.11, in the same order.

Case by case, run by run and the comparison of the lifting methods:
[`campaign_tables.md`](../experiments/results/tables/campaign_tables.md).
The LaTeX tables and the numbers quoted in the paper are the
`campaign_*.tex` files of [`results/tables/`](../experiments/results/tables/).

The fixing is not beneficial on every case. On `sm2` Gurobi needs less than 2 s and the
preprocessing about 6 s. On `p4hd` at α = 0.25 `BEST-H` fixes 3.6 % of the
variables and is slower than `BASE` (531 s against 156 s). On `zuck_large` at
α = 0.10 the outcome depends on the seed: `BASE` solves two seeds of three in
about 550 s, `BEST-H` solves one in 21 s, and the other runs stop at the time
limit with a relative gap below 10⁻⁵. These cases are in all the tables and
aggregates.

**Screening.** [`minelib_screening.py`](../experiments/minelib_screening.py)
computes, without Gurobi, the regions, the exact LP value and heuristic bound,
and the variables fixed by each method (`rc`, `full`, `selective`,
`threshold`) on every case
([`results/minelib_screening/`](../experiments/results/minelib_screening/)).
With `--highs` it also solves the LP with HiGHS and fixes with the reduced
costs of the dual optimum it returns
([`results/minelib_screening_highs/`](../experiments/results/minelib_screening_highs/)).

### History of the protocol

Two choices were changed before the campaign reported here was run. All its
runs were made afterwards, in one campaign (4 December 2026, 19:54, to
5 December 2026, 07:50), with the code of one commit (field `commit` of
`runs.jsonl`).

- **Cases.** A first selection had 19 cases, chosen by the rule of
  [`minelib_select.py`](../experiments/minelib_select.py)
  ([`cases_selection_v1.tsv`](../experiments/campaign/cases_selection_v1.tsv)),
  with capacities that differed from instance to instance. On 4 December 2026
  the authors replaced it with the uniform grid above, the same five
  capacities for all ten instances; the grid includes cases in which little
  or nothing can be fixed.
- **Aggregation rule.** The protocol as first fixed left out of the summary
  the easy cases and every case with a run at the memory limit, and computed
  the mean time only over the cases without such runs. In the first results
  of a preliminary campaign, interrupted and not used here, `BASE` reached the
  memory limit on `mclaughlin_limit` at α = 0.1 while the runs with fixing
  solved the case. The authors then replaced the rule with the uniform one
  described above: no case is excluded because of its outcome, every unsolved
  run counts 1800 s, and the easy cases are included, with the results
  without them given apart. Configurations and run settings were not changed
  ([`stats.py`](../experiments/campaign/stats.py)).

The decision to report in the paper the eight instances with more than 10 000
blocks was taken on 4 December 2026, before any run of the two smaller ones
(`zuck_small` and `newman1`), which follow the same protocol and are reported
here.

Up to 10 December 2026 this protocol was Section S3 of the supplementary
material of manuscript v3.1. It is now summarized in Section 5 of the paper
and given in full on this page.

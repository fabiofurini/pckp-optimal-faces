[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · **Experiments and results** · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Experiments and results

Contents:
- [PCKP benchmark](#pckp-benchmark)
- [Random precedence forests](#random-precedence-forests)
- [MineLib fixing campaign](#minelib-fixing-campaign)
- [First MineLib campaign (release v1.1.0)](#first-minelib-campaign-release-v110)

Each figure below is generated from the raw results by
[`make_figures.py`](../experiments/make_figures.py). The commands are in
[Reproducing](reproducing.md).

In every experiment, fixing sets an item of Z to 0, or an item of F to 1, when
its strongest reduced cost exceeds z_LP − LB. Every solution of value at
least LB is kept.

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
are in the supplementary material of the paper.

## MineLib fixing campaign

This is the experiment of Section 6.2 of the paper. Scripts, protocol and raw
results are in [`experiments/campaign/`](../experiments/campaign/).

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
[`strong_lb.tsv`](../experiments/campaign/results/strong_lb.tsv)). It stands
for an advanced primal heuristic and is not an autonomous method: its cost is
reported apart.

**Protocol** ([`config.json`](../experiments/campaign/config.json)). Gurobi
13 on one thread, zero gap, 6 GB of memory, seeds 1, 2 and 3; no start
solution and no cutoff, so the lower bound enters only through the fixing.
The budget of 1800 s is end to end: canonical sequence, its exact certificate,
heuristic, reduced costs, model construction and Gurobi. Every fixing decision
is certified in exact arithmetic ([details](engine.md#certified-fixing-macroitemsfixingpy)).

**Runs.** 50 cases × 5 configurations × 3 seeds = 750 runs. A fixing
configuration that fixes nothing has the model of `BASE`: its preprocessing is
measured, Gurobi is not run again, and its outcome is that of the `BASE` run
of the same seed shifted by the preprocessing time
(`status: derived` in [`runs.jsonl`](../experiments/campaign/results/runs.jsonl)).
Of the 750 runs, 552 were executed and 198 reconstructed; no run failed
([counts per configuration](../experiments/results/tables/campaign_tables.md#runs-executed-and-reconstructed)).

**Aggregation** ([`stats.py`](../experiments/campaign/stats.py)). A run is
solved or not resolved (time limit or memory limit; the raw results keep the
two apart). The time of a case is the median over the three seeds, unsolved
runs last. Times are aggregated by the shifted geometric mean (shift 10 s)
over all cases; an unsolved run counts 1800 s, which is a penalty and not the
time it consumed. No case is excluded because of its outcome.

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

Fixing does not pay everywhere. On `sm2` Gurobi needs less than 2 s and the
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

## First MineLib campaign (release v1.1.0)

This campaign is superseded by the one above. Its scripts and results are
kept unchanged: they are the tables of the first version of the manuscript
(`main.tex`).

It differs in three ways:
- 26 cases chosen in preliminary runs
  ([`minelib_cases.tsv`](../experiments/minelib_cases.tsv),
  [`results/minelib_preliminary/`](../experiments/results/minelib_preliminary/)),
  with capacities that vary from instance to instance;
- reduced costs in 64-bit arithmetic, replaced by floating-point lower bounds
  when the values do not fit (field `rc_mode` of `minelib_fixing.jsonl`);
- a strong lower bound taken from known values, not from certified solutions.

Scripts: [`minelib_fixing.py`](../experiments/minelib_fixing.py),
[`minelib_fixing.sh`](../experiments/minelib_fixing.sh); its screening:
[`minelib_screen.py`](../experiments/minelib_screen.py) (`minelib_screen.jsonl`). Rules and tables:
[`minelib_stats.py`](../experiments/minelib_stats.py),
[`minelib_fixing_table.py`](../experiments/minelib_fixing_table.py). Raw
results: `minelib_fixing.jsonl`, with the 12 out-of-memory errors in
`minelib_fixing.err`. `make experiments-v1.1.0` reruns it.

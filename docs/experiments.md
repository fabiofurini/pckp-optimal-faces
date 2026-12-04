[Home](../README.md) · [Architecture](architecture.md) · [Reproducing](reproducing.md) · **Experiments and results** · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Experiments and results

Contents:
- [PCKP benchmark](#pckp-benchmark)
- [Random precedence forests](#random-precedence-forests)
- [Hard MineLib instances](#hard-minelib-instances)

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

## Hard MineLib instances

**Instances.** The profits are the UPIT block values of MineLib and the
weights are the block tonnages. The capacity is one of the following:
- `own`: the capacity of the library;
- `fX` = ⌊X · w(M_q)⌋, where w(M_q) is the weight of the optimal closure
  without capacity.

**Case selection.** The 26 cases of
[`minelib_cases.tsv`](../experiments/minelib_cases.tsv) were chosen in
preliminary runs, kept in
[`results/minelib_preliminary/`](../experiments/results/minelib_preliminary/):
1. [`minelib_screen.py`](../experiments/minelib_screen.py), whose output is
   `minelib_screen.jsonl`;
2. short Gurobi runs.

The cases kept are those that the plain model does not solve quickly.

**Protocol.** [`minelib_fixing.py`](../experiments/minelib_fixing.py) gives
Gurobi 13 the model and nothing else: no cutoff and no start solution. Each run
uses one thread, zero gap, a 1800 s limit, 6 GB of memory and seeds 1, 2 and
3. There are three variants:
- `base` (Base): the full model;
- `fix_heur` (Heuristic LB): fixing with LB = the macroitem heuristic, available before any
  search;
- `fix_adv` (Strong LB): fixing with a strong LB that stands for an advanced heuristic. It
  is the optimum or, where no run proves it, the best value found by the
  `base` runs. For `mclaughlin_limit f0.05`, where every run fails, it is a
  value from the preliminary runs. This variant shows what an advanced
  heuristic could achieve; it is not an autonomous algorithm.

The time of the reduced costs counts in the total time.

On p4hd the reduced costs are exact. On the other instances the scaled values
exceed the 64-bit range of the engine, so valid lower bounds are used, which
can only fix fewer items ([details](engine.md#integer-scaling-macroitemsfastrcpy)).
The field `rc_mode` of `minelib_fixing.jsonl` records which of the two was
used.

**Outcomes and aggregation rules.** They are stated and implemented in
[`minelib_stats.py`](../experiments/minelib_stats.py), which generates the
tables and macros of the paper; the plain-text summary and the figures apply
the same rules and give the same values.
- A run is solved, stopped by the time limit (TL), or stopped by the memory
  limit (ML: Gurobi raises "Out of memory" inside `optimize`; the 12 such
  errors are in [`minelib_fixing.err`](../experiments/results/minelib_fixing.err),
  and no run failed for another reason).
- The time of a run is its total time, reduced costs included; a TL run counts
  with its recorded time (at least 1800 s). ML runs have no time and none is
  imputed.
- The time of a case is the median over the three seeds, unsolved runs ranked
  after solved ones. With two solved runs this is the slower of the two; with
  at most one, the median run is unsolved and the table shows TL or ML.
- Times are aggregated by the shifted geometric mean (shift 10 s) over the 24
  *comparable* cases, in which every run is solved or TL. The other 2 cases
  (mclaughlin_limit f0.05 and f0.1) are counted only by outcome.
- The exit gap is Gurobi's relative gap at exit, defined for TL runs; its
  statistic is the median over the TL runs, computed separately from the
  times.

**Results.**

| | solved (24 cases, 72 runs) | TL | shifted geometric mean of times | speed-up | median exit gap of TL runs | solved (all 26 cases, 78 runs) | TL | ML |
|---|---|---|---|---|---|---|---|---|
| Base | 52 | 20 | 450 s | 1.00 | 0.0342 % | 52 | 20 | 6 |
| Heuristic LB | 58 | 14 | 185 s | 2.43 | 0.0118 % | 61 | 14 | 3 |
| Strong LB | 56 | 16 | 123 s | 3.67 | 0.0110 % | 59 | 16 | 3 |

The case-by-case and run-by-run tables are
[`minelib_fixing.tex`](../experiments/results/tables/minelib_fixing.tex) and
[`minelib_fixing_seeds.tex`](../experiments/results/tables/minelib_fixing_seeds.tex)
(Tables 3 and S2 of the paper).

![Gurobi time per MineLib case](../experiments/results/figures/minelib_times.svg)

![Runs solved, at the time limit, out of memory](../experiments/results/figures/minelib_solved.svg)

The cases where Gurobi fails or fixing does not help are kept in the results:
- on `mclaughlin_limit f0.05` every variant runs out of memory;
- on `mclaughlin_limit f0.1` only `base` runs out of memory;
- on `zuck_large f0.1` the plain model is solved more often than the fixed
  ones;
- on the kd cases that no variant solves, fixing only lowers the exit gap
  slightly.

![Exit gap of the runs that reach the time limit](../experiments/results/figures/minelib_gaps.svg)

A run stopped by the memory limit appears in the raw results as a record
with status `proc_fail:1` and no results.

# Experiments of the paper, version 3.2

[Home](../../README.md) · [Experiments and results](../../docs/experiments.md) · [Environment of the runs](../results/ENVIRONMENT.md)

Version 3.2 of the paper compares the strongest reduced costs with three classical
fixing techniques. This folder holds the scripts and the raw results of its
experiments. Every number and table of the paper comes from one machine.

| machine | experiments of the paper | raw results |
|---|---|---|
| **Intel Core i7-12700**, 32 GB, Ubuntu 22.04, Python 3.10.12, SciPy 1.15.3, NumPy 2.2.6, Gurobi 13.0.3, g++ 11.4 | Section 6.2 (PCKP benchmark), Section 6.3 (MineLib campaign, static counts, preprocessing work), Table A.1 | the `*_i7` files of this folder, [`benchmark_i7/`](benchmark_i7), [`screening_i7/`](screening_i7) |
| same machine | Section 6.3, comparison with the dual optimal solution of HiGHS (no Gurobi) | [`../results/minelib_screening_highs/`](../results/minelib_screening_highs), [`../campaign/results/runs.jsonl`](../campaign/results/runs.jsonl) |

An earlier draft of version 3.2 (release v1.2.0) used an Intel Core i5-14500T
(14 GB, Ubuntu 26.04, Python 3.14.4, SciPy 1.18.1, Gurobi 13.0.3) with 600 s and
two seeds. Its raw results and tables are kept for reference (`campaign_v32.jsonl`,
`campaign_v32.log`, `all.jsonl`, [`screening_i5/`](screening_i5),
[`benchmark_i5/`](benchmark_i5), [`tables_i5/`](tables_i5)); `--i5` regenerates
them. Timings differ between the machines; optimal values, LP values and fixed
variables do not, since they are exact (the static counts `all.jsonl` and
`all_i7.jsonl` coincide apart from the timings).

## Fixing techniques

On each MineLib case the following sets of variables are fixed before Gurobi
(heuristic lower bound `-H` from the macroitem heuristic, strong lower bound `-S`
from the best known integer value):

| configuration | fixes |
|---|---|
| `BASE` | nothing |
| `UP` | the items outside the ultimate pit, to 0 |
| `KNOWN-H`, `KNOWN-S` | `UP` + closure-weight test (w(cl(i)) > c, to 0) + block pegging with the canonical dual solution |
| `RC-H`, `RC-S` | canonical reduced costs |
| `BEST-H`, `BEST-S` | strongest reduced costs (exact, THRESHOLD) |
| `BESTK-H`, `BESTK-S` | `UP` + closure-weight test + strongest reduced costs |

Block pegging is computed in floating point with a relative safety margin of
1e-7. The strongest reduced costs are certified in exact arithmetic.

## Files

| file | contents |
|---|---|
| [`pilot.py`](pilot.py) | one run: one case, one configuration, one seed (protocol of [`../campaign/run.py`](../campaign/run.py)) |
| [`queue3.txt`](queue3.txt) | the queue of the campaign: 50 cases (the 40 above and the 10 of the two smaller instances) × 8 configurations × 3 seeds |
| [`run_i7.sh`](run_i7.sh), [`sched_i7.py`](sched_i7.py) | the whole run on the i7 and its scheduler |
| [`campaign_i7.jsonl`](campaign_i7.jsonl), [`campaign_i7.log`](campaign_i7.log), [`run_i7.log`](run_i7.log) | one line per run, and the logs |
| [`queue_s.txt`](queue_s.txt), [`campaign_i7_s.jsonl`](campaign_i7_s.jsonl), [`campaign_i7_s.log`](campaign_i7_s.log) | `KNOWN-S` and `BESTK-S` (added on 27 Dec 2026, same protocol): the queue, 50 cases × 2 configurations × 3 seeds, the runs and the log |
| [`static_fixing.py`](static_fixing.py), [`cone.cpp`](cone.cpp) | static counts of the variables fixed by each technique, no Gurobi |
| [`all_i7.jsonl`](all_i7.jsonl) | the static counts, 50 cases × 2 lower bounds |
| [`screening_i7/`](screening_i7) | `minelib_screening.py --grid-only`: maximum flows and seconds of the fixing phase |
| [`benchmark_i7/`](benchmark_i7) | `make experiments-benchmark`: PCKP benchmark, random forests, branch and bound |
| [`analyze_v32.py`](analyze_v32.py) | writes `tables/numbers_v32_data.tex`, `tab_minelib_v32.tex` (Table 2), `tab_cases_v32.tex` (Table A.1) |
| [`fig_profiles_v32.py`](fig_profiles_v32.py) | writes `tables/fig_profiles_v32.pdf` (Figure 3: runs solved within t and performance profile) and `tables/numbers_v32_profile.tex`; needs matplotlib and LaTeX |
| [`bench_macros_v32.py`](bench_macros_v32.py) | writes `tables/numbers_v32_bench.tex` (Section 6.2) |
| [`highs_i7_macros.py`](highs_i7_macros.py) | writes `tables/numbers_highs_i7.tex` (HiGHS comparison) |
| [`tables/`](tables) | the files that the paper inputs, as generated |
| [`sched3.py`](sched3.py), `campaign_v32.*`, `all.jsonl`, `screening_i5/`, `benchmark_i5/`, [`tables_i5/`](tables_i5) | the earlier campaign on the i5 (600 s, seeds 1 and 2), for reference |

## Protocol of the MineLib campaign

- 40 cases: the eight MineLib instances with more than 10 000 blocks, at five
  capacities (Table A.1 also reports the two smaller instances, 50 cases in all).
- Seeds 1, 2 and 3: seeds 1 and 2 ran first, seed 3 afterwards, and the paper
  uses all three. `KNOWN-S` and `BESTK-S` ran on 27 Dec 2026, after the
  campaign, on the same machine and with the same rules (`queue_s.txt`).
- Gurobi 13.0.3, one thread, `MemLimit` 4 GB, 1200 s end to end (reading,
  preprocessing and solution), no start solution, no cutoff.
- At most eight runs at a time, each pinned to one of the eight performance cores
  (CPUs 0, 2, ..., 14; their hyperthread siblings and the efficiency cores stay
  idle). A run starts only if at least 3.5 GB of memory are available; at most two
  `mclaughlin_limit` runs at a time. The screening, the static counts and the PCKP
  benchmark, which measure times of the fixing phase, ran alone, between seeds 1-2
  and seed 3.
- A run is solved when Gurobi proves optimality within 1200 s. Unsolved runs count
  as 1200 s. Per case and configuration the time is the median over the three
  seeds; the shifted geometric mean (shift 10 s) is taken over the cases.

## Reproducing the tables of the paper

From the raw results, without rerunning anything:

```bash
cd experiments/campaign_v32
python3 analyze_v32.py
python3 fig_profiles_v32.py
python3 bench_macros_v32.py
python3 highs_i7_macros.py
```

The runs themselves need Gurobi and the MineLib instances (`../../get_instances.sh`):

```bash
g++ -O2 -shared -fPIC -o libcone.so cone.cpp      # for static_fixing.py
python3 static_fixing.py > all.jsonl
python3 pilot.py <instance> <capacity> <configuration> <seed>
./run_i7.sh                                       # the whole run (set SCHED_DEADLINE first)
SCHED_QUEUE=queue_s.txt python3 sched_i7.py campaign_i7_s.jsonl campaign_i7_s.log 1,2,3   # KNOWN-S, BESTK-S
```

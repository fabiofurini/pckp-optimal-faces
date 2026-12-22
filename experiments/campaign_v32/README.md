# Experiments of the paper, version 3.2

[Home](../../README.md) · [Experiments and results](../../docs/experiments.md) · [Environment of the runs](../results/ENVIRONMENT.md)

Version 3.2 of the paper compares the strongest reduced costs with three classical
fixing techniques, and reruns all the experiments that involve Gurobi on a new
machine. This folder holds the scripts and the raw results of these runs. Each
number and table of the paper comes from one of the two machines below.

| machine | experiments of the paper | raw results |
|---|---|---|
| **Intel Core i5-14500T**, 14 GB, Ubuntu 26.04, Python 3.14.4, SciPy 1.18.1, Gurobi 13.0.3 | Section 6.2 (PCKP benchmark), Section 6.3 (MineLib campaign, static counts, preprocessing work), Table A.1 | this folder |
| **Intel Core i7-12700**, 32 GB, Ubuntu 22.04, Python 3.10.12, SciPy 1.15.3 (HiGHS) | Section 6.3, comparison with the dual optimal solution of HiGHS only (no Gurobi) | [`../results/minelib_screening_highs/`](../results/minelib_screening_highs), [`../campaign/results/runs.jsonl`](../campaign/results/runs.jsonl) |

The two machines run independent experiments: no number of the paper combines
measurements of both. Timings differ between the machines; optimal values, LP
values and fixed variables do not, since they are exact. The other results of the
i7 in [`../results/`](../results) and [`../campaign/results/`](../campaign/results)
are those of version 3.1 (release v1.1.2), kept for reference.

## Fixing techniques

On each MineLib case the following sets of variables are fixed before Gurobi
(heuristic lower bound `-H` from the macroitem heuristic, strong lower bound `-S`
from the best known integer value):

| configuration | fixes |
|---|---|
| `BASE` | nothing |
| `UP` | the items outside the ultimate pit, to 0 |
| `KNOWN-H` | `UP` + closure-weight test (w(cl(i)) > c, to 0) + block pegging with the canonical dual solution |
| `RC-H`, `RC-S` | canonical reduced costs |
| `BEST-H`, `BEST-S` | strongest reduced costs (exact, THRESHOLD) |
| `BESTK-H` | `UP` + closure-weight test + strongest reduced costs |

Block pegging is computed in floating point with a relative safety margin of
1e-7. The strongest reduced costs are certified in exact arithmetic.

## Files

| file | contents |
|---|---|
| [`pilot.py`](pilot.py) | one run: one case, one configuration, one seed (protocol of [`../campaign/run.py`](../campaign/run.py)) |
| [`sched3.py`](sched3.py), [`queue3.txt`](queue3.txt) | the scheduler of the campaign and its queue |
| [`campaign_v32.jsonl`](campaign_v32.jsonl), [`campaign_v32.log`](campaign_v32.log) | one line per run, and the scheduler log |
| [`static_fixing.py`](static_fixing.py), [`cone.cpp`](cone.cpp) | static counts of the variables fixed by each technique, no Gurobi |
| [`all.jsonl`](all.jsonl) | the static counts, 50 cases × 2 lower bounds |
| [`screening_i5/`](screening_i5) | `minelib_screening.py --grid-only`: maximum flows and seconds of the fixing phase |
| [`benchmark_i5/`](benchmark_i5) | `make experiments-benchmark` on the i5: PCKP benchmark, random forests, branch and bound |
| [`analyze_v32.py`](analyze_v32.py) | writes `tables/numbers_v32_data.tex`, `tab_minelib_v32.tex`, `tab_cases_v32.tex` |
| [`bench_macros_v32.py`](bench_macros_v32.py) | writes `tables/numbers_v32_bench.tex` (Section 6.2) |
| [`highs_i7_macros.py`](highs_i7_macros.py) | writes `tables/numbers_highs_i7.tex` (HiGHS comparison, i7) |
| [`tables/`](tables) | the files that the paper inputs, as generated |

## Protocol of the MineLib campaign

- 40 cases: the eight MineLib instances with more than 10 000 blocks, at five
  capacities (Table A.1 also reports the two smaller instances, 50 cases in all).
- Seeds 1 and 2. The choice was made before any seed-2 result, because the night
  was too short for a third seed.
- Gurobi 13.0.3, one thread, `MemLimit` 4 GB, 600 s end to end (reading,
  preprocessing and solution), no start solution, no cutoff.
- Each run is pinned to one performance core. A run starts only if at least
  3.5 GB of memory are available; `mclaughlin_limit` runs one at a time.
- A run is solved when Gurobi proves optimality within 600 s. Unsolved runs count
  as 600 s. Per case and configuration the time is the mean over the two seeds;
  the shifted geometric mean (shift 10 s) is taken over the cases.

## Reproducing the tables of the paper

From the raw results, without rerunning anything:

```bash
cd experiments/campaign_v32
python3 analyze_v32.py
python3 bench_macros_v32.py
python3 highs_i7_macros.py
```

The runs themselves need Gurobi and the MineLib instances (`../../get_instances.sh`):

```bash
g++ -O2 -shared -fPIC -o libcone.so cone.cpp      # for static_fixing.py
python3 static_fixing.py > all.jsonl
python3 pilot.py <instance> <capacity> <configuration> <seed>
python3 sched3.py campaign_v32.jsonl campaign_v32.log   # the whole campaign (edit DEADLINE in sched3.py first)
```

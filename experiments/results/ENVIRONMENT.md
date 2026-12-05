# Environment of the reported runs

All runs use **one thread**. The first line or lines of each CSV record the
software versions and the platform of the run.

## PCKP benchmark and random precedence forests

`forest_fixing.csv`, `literature_fixing.csv`, `rc_timing.csv` and `bb_fixing.csv`.

| | |
|---|---|
| CPU | Intel Core i5-14500T |
| RAM | 14 GB |
| OS | Linux 7.0 (Ubuntu 26.04 LTS) |
| software | Python 3.14.4, NumPy 2.5.5, SciPy 1.18.1, OR-Tools 9.15, Gurobi 13.0.3 |

Each instance runs in its own memory-capped process, one at a time.

## MineLib screening and fixing campaign

`minelib_screening/`, `minelib_screening_highs/` and `../campaign/results/`.

| | |
|---|---|
| CPU | Intel Core i7-12700 (20 logical CPUs) |
| RAM | 32 GB |
| OS | Linux 6.8 (Ubuntu 22.04 LTS), g++ 11.4 |
| software | Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3 (with its HiGHS), OR-Tools 9.15, python-igraph 1.0.0, Gurobi 13.0.3 |

Every package version of this environment is pinned in
[`requirements-experiments.txt`](../../requirements-experiments.txt).

At most six runs at a time, each one Gurobi thread with `MemLimit` 6 GB; at
most three at a time on `mclaughlin_limit`. A run starts only when at least
8 GB of memory are available. Available memory and swap were logged every
30 s (`../campaign/results/memory.log`). Every line of `runs.jsonl` records
the commit of the code, the software versions and the platform.

## First MineLib campaign (release v1.1.0)

`minelib_fixing.jsonl` and `minelib_screen.jsonl`.

| | |
|---|---|
| CPU | Intel Core i7-12700 |
| RAM | 32 GB |
| OS | Linux 6.8 (Ubuntu 22.04 LTS), g++ 11.4 |
| software | Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3, OR-Tools 9.15, Gurobi 13.0.3 |

Eight runs at a time, each one Gurobi thread with `MemLimit` 6 GB.

Timings will differ on other machines. The values must not: optimal values,
LP values and fixed variables are exact.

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

## Hard MineLib instances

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

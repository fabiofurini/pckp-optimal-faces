# Macroitems and optimal faces in the precedence-constrained knapsack LP relaxation

[![ci](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml/badge.svg)](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/fabiofurini/pckp-optimal-faces)](https://github.com/fabiofurini/pckp-optimal-faces/releases)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org)

**V. Dose, F. Furini, M. Locatelli** — replication package of the paper.

The LP relaxation of the precedence-constrained knapsack problem (PCKP) is
solved by parametric maximum closure: the *canonical macroitems* give the
optimal solution at every capacity, its full, fractional and null regions
`F`, `H`, `Z`, and a canonical dual certificate. The paper describes both
optimal faces. A consequence is that the strongest reduced cost of every item
over the whole dual optimal face is a closure problem inside its region. This
repository computes these reduced costs exactly with an incremental
maximum-flow engine in C++ (valid lower bounds when the values exceed its
64-bit range, see [the engine](docs/engine.md)), and uses them to fix variables before an integer
programming solver. On hard open-pit instances built from MineLib, the fixing
solves more cases within the time limit and divides the geometric mean of
Gurobi's times by more than two.

**Contents:** [overview](#what-is-where) · [installation](#installation) ·
[reproducing the experiments](#reproducing-the-experiments) ·
[figures](#figures) · [provenance of the code](#provenance-of-the-code) ·
[statements, code and tests](docs/correspondence.md) ·
[the C++ engine](docs/engine.md) · [licence](#licence)

![architecture](docs/architecture.svg)

## What is where

| | where |
|---|---|
| canonical macroitem sequence, LP at any capacity, canonical dual | [`macroitems/path.py`](macroitems/path.py), [`macroitems/closure.py`](macroitems/closure.py) |
| strongest reduced costs over the dual optimal face, reference implementation (one maximum closure per item) | [`macroitems/dual.py`](macroitems/dual.py) |
| the same, fast and exact, in C++ (*Implementation* paragraph of the paper; [details](docs/engine.md)) | [`macroitems/cpp/rc_engine.cpp`](macroitems/cpp/rc_engine.cpp), called through [`macroitems/fastrc.py`](macroitems/fastrc.py) |
| optimal faces, inseparability classes | [`macroitems/faces.py`](macroitems/faces.py), [`macroitems/classes.py`](macroitems/classes.py) |
| algorithms on precedence forests | [`macroitems/forests.py`](macroitems/forests.py) |
| macroitem integer heuristic (the lower bound of fixing) | [`macroitems/stats.py`](macroitems/stats.py) |
| tests of the statements, of the running example, of the C++ engine against the reference and brute force, numerical boundary cases | [`tests/`](tests/) ([which test checks which statement](docs/correspondence.md)) |
| experiment scripts | [`experiments/`](experiments/) |
| raw results, one row per run | [`experiments/results/`](experiments/results/) (machines and versions: [`ENVIRONMENT.md`](experiments/results/ENVIRONMENT.md)) |
| LaTeX tables and quoted numbers, generated from the results | [`experiments/results/tables/`](experiments/results/tables/) |
| figures, generated from the results | [`experiments/results/figures/`](experiments/results/figures/) |

## Installation

```bash
git clone https://github.com/fabiofurini/pckp-optimal-faces && cd pckp-optimal-faces
pip install -e ".[fast,test]"     # numpy, scipy, OR-Tools and igraph max flow, pytest
pip install gurobipy               # only for the experiments that solve the integer problem
./get_instances.sh                 # benchmark instances -> instances_raw/
python -m pytest                   # mathematical and engine tests, about a minute; no solver needed
```

The C++ engine is compiled with `g++ -O3` the first time it is used, into
`~/.cache/macroitems` (or `$MACROITEMS_CPP`); editable and normal installs both work. The
instances are not ours. They are redistributed unmodified in the release of this
repository, and `ATTRIBUTION.txt` in the archive names their authors:
- the PCKP benchmark of Boland et al. (2012) and Espinoza et al. (2015);
- MineLib, by Espinoza et al. (2013).

## Reproducing the experiments

```bash
make test       # the tests
make check      # the frozen code is unchanged, and every table is reproduced from the raw results
make tables     # regenerate experiments/results/tables/ (no solver)
make figures    # regenerate experiments/results/figures/ (pip install -e ".[figures]")
make experiments   # rerun every experiment (Gurobi licence; about two days)
```

Regenerating tables and figures never reruns a solver: it reads the raw results.

Every table and every number of the computational section is produced by these
commands from the files in `experiments/results/`. None is typed by hand.

| in the paper | command | raw results | time |
|---|---|---|---|
| PCKP benchmark: faces and fixing (table and text) | `literature_fixing.py`, then `literature_fixing_table.py` | `literature_fixing.csv` | ~15 min |
| PCKP benchmark: time of the strongest reduced costs (table columns) | `rc_timing.py` | `rc_timing.csv` | ~4 min |
| PCKP benchmark: Gurobi with and without fixing (text) | `bb_fixing.py`, then `bb_table.py` | `bb_fixing.csv` | ~30 min |
| random precedence forests (table and text) | `forest_fixing.py`, then `forest_fixing_table.py` | `forest_fixing.csv` | ~2 min |
| hard MineLib instances: Gurobi with and without fixing | `minelib_fixing.sh`, then `minelib_fixing_summary.py` | `minelib_fixing.jsonl` | ~43 h of runs, ~6 h with 8 in parallel |

```bash
# PCKP benchmark
python experiments/literature_fixing.py --out experiments/results/literature_fixing.csv
python experiments/rc_timing.py --out experiments/results/rc_timing.csv
python experiments/literature_fixing_table.py experiments/results/literature_fixing.csv \
       --rc-timing experiments/results/rc_timing.csv \
       --rows experiments/results/tables/literature_fixing.tex \
       --macros experiments/results/tables/literature_fixing_macros.tex
python experiments/bb_fixing.py --variants base,best --worker-cap-gb 8 --mem-limit-gb 4 \
       --out experiments/results/bb_fixing.csv
python experiments/bb_table.py experiments/results/rc_timing.csv experiments/results/bb_fixing.csv \
       --rows experiments/results/tables/bb_fixing.tex --macros experiments/results/tables/bb_fixing_macros.tex

# random precedence forests
python experiments/forest_fixing.py --out experiments/results/forest_fixing.csv
python experiments/forest_fixing_table.py experiments/results/forest_fixing.csv \
       --rows experiments/results/tables/forest_fixing.tex \
       --macros experiments/results/tables/forest_fixing_macros.tex

# hard MineLib instances
bash experiments/minelib_fixing.sh                 # JOBS=8 parallel runs by default
python experiments/minelib_fixing_summary.py experiments/results/minelib_fixing.jsonl
```

Timings depend on the machine. The values do not: LP values, optima and fixed
variables are exact. Each script checks that all its variants reach the same
optimum.

### PCKP benchmark

The benchmark has 23 instances, each at its own capacity. For each one, the
script records:
- the regions F, H and Z;
- k₀ and the dimensions of both optimal faces;
- the integer optimum certified by Gurobi;
- the share of variables fixed by three kinds of reduced costs: those of the dual
  optimum returned by HiGHS, the canonical ones and the strongest ones. Fixing
  uses the optimum and, separately, the macroitem heuristic.

`rc_timing.py` times the strongest reduced costs computed one maximum closure
per item (`cold`) against the incremental C++ engine (`tree`). In `bb_fixing.py`,
Gurobi (one thread, zero gap, seeds 1, 2, 3) solves the full model and the model
after fixing. Both runs receive the heuristic value as a cutoff.

### Random precedence forests

There are 9 classes of 30 forests with n = 150, and each instance has its own
seed. Every attempt is a row of the CSV, including the discarded ones together
with the reason.

### Hard MineLib instances

The instances of the PCKP literature are easy for Gurobi. To see the effect of
fixing on hard instances, the capacity of the MineLib instances (UPIT profits,
tonnage weights) is set either to the library one (`own`) or to
`fX` = ⌊X · w(M_q)⌋, where w(M_q) is the weight of the optimal closure without
capacity. The 26 cases of
[`minelib_cases.tsv`](experiments/minelib_cases.tsv) were chosen in preliminary
runs: [`minelib_screen.py`](experiments/minelib_screen.py), whose output is
`minelib_screen.jsonl`, followed by short Gurobi runs. They are the cases that
the plain model does not solve quickly.

[`minelib_fixing.py`](experiments/minelib_fixing.py) gives Gurobi nothing but
the model: no cutoff and no start solution. Gurobi runs with one thread, zero
gap, 1800 s, 6 GB of memory and seeds 1, 2, 3, in three variants:
- `base`: the full model;
- `fix_heur`: fixing with LB = the macroitem heuristic;
- `fix_adv`: fixing with a strong LB that stands for an advanced heuristic,
  namely the optimum or, where no run proves it, the best value found by the
  `base` runs (for `mclaughlin_limit f0.05`, where every run fails, a value from
  the preliminary runs).

Fixing sets an item of Z to 0, or an item of F to 1, when its strongest reduced
cost exceeds z_LP − LB. This keeps every solution of value ≥ LB. The time of
the reduced costs counts in the total time.

The summary on the 24 cases where every variant runs gives these totals.
Timeouts count as 1800 s, and times are summarised by the shifted geometric
mean (shift 10 s) of the medians over the seeds.

| | runs solved | geometric mean of times | median exit gap of unsolved runs |
|---|---|---|---|
| base | 52/72 | 450 s | 0.034% |
| fix_heur | 58/72 | 185 s | 0.012% |
| fix_adv | 56/72 | 123 s | 0.011% |

The cases where Gurobi fails or fixing does not help are kept in the results:
- on `mclaughlin_limit f0.05` every variant runs out of memory;
- on `mclaughlin_limit f0.1` only `base` runs out of memory;
- on `zuck_large f0.1` the plain model is solved more often than the fixed ones.

## Figures

Generated by [`experiments/make_figures.py`](experiments/make_figures.py) from the raw results.

| | |
|---|---|
| ![fixing on the benchmark](experiments/results/figures/benchmark_fixing.svg) | ![C++ engine](experiments/results/figures/rc_engine_speed.svg) |
| ![MineLib times](experiments/results/figures/minelib_times.svg) | ![MineLib solved runs](experiments/results/figures/minelib_solved.svg) |
| ![MineLib exit gaps](experiments/results/figures/minelib_gaps.svg) | |

The *strong lower bound* of the MineLib experiment is the optimum or the best
value found by the runs without fixing. It shows what an advanced heuristic
could achieve, and is not an autonomous algorithm. The fixing with the
macroitem heuristic uses only information available before any search.

## Provenance of the code

The algorithms are developed in a separate repository. The files listed in
[`SNAPSHOT.json`](SNAPSHOT.json) (the `macroitems` package, its C++ engine and
the mathematical tests) are a verbatim, frozen copy of that repository at the
commit recorded there, with the SHA-256 of every file. They must not be edited
here, and `python tools/verify_snapshot.py`, also run by the CI, checks that
they are unchanged. Everything else, including the experiments, the results
and the generators of tables and figures, belongs to this package. Nothing in
it needs access to another repository.

## Licence

MIT, see [`LICENSE`](LICENSE). Gurobi is not included. Install it yourself under
your own licence.

[Home](../README.md) · [Architecture](architecture.md) · **Reproducing** · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Reproducing the results

## Installation

**Requirements.**
- Python 3.10 or later, with `pip` and `venv`.
- A C++17 compiler invoked as `g++` (and `gcc`). The C++ engine is compiled
  the first time it is used; the library goes to `~/.cache/macroitems`, or to
  `$MACROITEMS_CPP` if it is set.
- GNU Make, `bash`, `curl`, `unzip`, and `sha256sum` or `shasum`, for the
  commands below and for `get_instances.sh`.
- Only for the experiments that solve the integer problem
  (`make experiments-benchmark`, `make experiments-campaign`): Gurobi (our runs used
  13.0.3) with `gurobipy` and a Gurobi licence of your own. Gurobi is not included. The
  tests, the tables, the figures and the MineLib screening do not need it.
- **Operating system.** Installation, tests, tables, figures and
  `get_instances.sh` work on Linux and macOS (the `instances` workflow checks
  the script on both). `make experiments-benchmark` and
  `make experiments-campaign` read `/proc/meminfo`, set memory limits and use
  GNU `readlink -f`, as on the Linux machines of our runs: run them on Linux.

```bash
git clone --branch v1.1.2 --depth 1 https://github.com/fabiofurini/pckp-optimal-faces
cd pckp-optimal-faces
python3 -m venv .venv
source .venv/bin/activate          # the commands below use the python of this environment
pip install -e ".[fast,test]"      # numpy, scipy, OR-Tools and igraph max flow, pytest
pip install -e ".[figures]"        # matplotlib, only to regenerate the figures
pip install gurobipy               # only for the integer experiments; needs a Gurobi licence
./get_instances.sh                 # instances -> instances_raw/, checksummed
make test                          # mathematical and engine tests, about a minute; no solver needed
```

`--branch v1.1.2` checks out the release cited by the paper
([releases page](https://github.com/fabiofurini/pckp-optimal-faces/releases)).

The exact environment of the MineLib experiments (Ubuntu 22.04, Python
3.10.12, g++ 11.4, every package version, Gurobi 13.0.3) is pinned in
[`requirements-experiments.txt`](../requirements-experiments.txt):

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements-experiments.txt
pip install -e . --no-deps
```

## Instances and licences

The code of this repository is under the MIT licence ([`LICENSE`](../LICENSE)).
The instances are not ours, are not covered by that licence, and keep the
terms of their authors. `./get_instances.sh` gets them from their official
sources and checks every file against
[`tools/minelib_sha256.txt`](../tools/minelib_sha256.txt),
[`tools/pckp_sha256.txt`](../tools/pckp_sha256.txt) and
[`tools/pckp_run_sha256.txt`](../tools/pckp_run_sha256.txt).

- **PCKP benchmark** (23 instances, telecom A–K and mining L–W). Boland,
  Bley, Fricke, Froyland and Sotirov, *Clique-based facets for the precedence
  constrained knapsack problem*, Math. Program. 133 (2012); also used by
  Espinoza, Goycoolea and Moreno, Discrete Appl. Math. 194 (2015). The official
  record, at the University of Newcastle
  ([Figshare 29017238](https://openresearch.newcastle.edu.au/articles/dataset/Precedence_constrained_knapsack_problem_data_instances/29017238)),
  is marked *all rights reserved*, so the files are not redistributed here:
  the script downloads them from that record and writes the `.lp.dat` files
  read by the experiments from the official `.lp` files
  ([`tools/pckp_dat_from_lp.py`](../tools/pckp_dat_from_lp.py)), in
  `instances_raw/pckp_benchmark/`. On the ten telecom instances A–J the result
  is byte for byte the file read by our runs. On the other 13 (K–W) it is the
  same instance with the items numbered as in the `.lp` file: we checked that
  the item bijection between the two files preserves the number of items, the
  number of arcs, the capacity, every profit and weight (as written) and maps
  the precedence arcs one to one.
  [`tools/pckp_run_numbering.py`](../tools/pckp_run_numbering.py), called by
  the script, applies that bijection (stored in
  [`tools/pckp_run_numbering/`](../tools/pckp_run_numbering/), item indices
  only) and writes `instances_raw/pckp_benchmark_runs/`, whose 23 `.lp.dat`
  files are byte for byte the input of our runs; the `experiments-benchmark`
  target reads them.

  The numbering does not change the mathematical problem: the LP value, the
  optimal faces, the strongest reduced costs and the variables they fix, and
  the integer optimum are the same. It can change what depends on the order of
  the variables and constraints: the running times of the solvers, and which
  optimal dual solution a solver returns (so the reduced costs of the dual
  optimum given by HiGHS, and the variables they fix). To reproduce our runs
  exactly, use `instances_raw/pckp_benchmark_runs/`.
- **MineLib** (ten open-pit instances). Espinoza, Goycoolea, Moreno and
  Newman, *MineLib: a library of open pit mining problems*, Ann. Oper. Res.
  206 (2013), <https://mansci-web.uai.cl/minelib/>, licensed by its authors
  under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The
  script downloads the ten instances, unmodified, from the archive attached
  to [release v1.0.0](https://github.com/fabiofurini/pckp-optimal-faces/releases/tag/v1.0.0),
  with the licence notice. To take them from the MineLib page instead, put
  the `.blocks`, `.prec`, `.upit` and `.cpit` files in `instances_raw/minelib/`
  and run `./get_instances.sh --verify minelib`. `--verify` alone checks,
  without downloading, both collections already in `instances_raw/`.

## Commands

```bash
make test       # the tests
make check      # the frozen code is unchanged, and every table is reproduced from the raw results
make tables     # regenerate experiments/results/tables/ (no solver)
make figures    # regenerate experiments/results/figures/ (matplotlib)

make experiments              # all the experiments below, in this order (Gurobi licence; about 30 h)
make experiments-benchmark    #   PCKP benchmark and random forests (Gurobi; about 1 h)
make experiments-screening    #   MineLib screening, with and without HiGHS (no Gurobi; about 16 h)
make experiments-campaign     #   MineLib fixing campaign (Gurobi; about 12 h with JOBS=6 runs at once)
```

The targets run one at a time, also under `make -j` (`.NOTPARALLEL`): the
experiments measure running times and must not share the machine, and the
campaign tables use the screening results, so `make experiments` runs the
benchmark, the screening and the campaign in this order. The only parallelism
is inside the campaign (`JOBS`).

Regenerating the tables and the figures reads the raw results and never runs
a solver. Every table, figure and number of the computational section comes
from the files in `experiments/results/` and `experiments/campaign/results/`,
through these commands; none is typed by hand.

The `experiments-*` targets write only under `rerun/` (`make experiments
RERUN=dir` to choose another directory): the published results are never
overwritten. Each target ends with the tables of the rerun in `rerun/tables/`,
to compare with `experiments/results/tables/`. The campaign driver is
resumable: a run already in `rerun/campaign/runs.jsonl` is skipped.

The campaign has 750 runs (50 cases, 5 configurations, 3 seeds). Gurobi is
run 552 times; the other 198 runs belong to configurations that fix no
variable, so their model is that of `BASE`, and their outcome is reconstructed
from the `BASE` run of the same seed, delayed by their own preprocessing
([details](experiments.md#minelib-fixing-campaign)). The paper and the website
report the same counts.

## Experiment by experiment

| in the paper | command | raw results | time |
|---|---|---|---|
| PCKP benchmark: faces and fixing (table and text) | `literature_fixing.py`, then `literature_fixing_table.py` | `literature_fixing.csv` | about 12 min |
| PCKP benchmark: time of the strongest reduced costs | `rc_timing.py` | `rc_timing.csv` | about 3 min |
| PCKP benchmark: Gurobi with and without fixing (text) | `bb_fixing.py`, then `bb_table.py` | `bb_fixing.csv` | about 30 min |
| random precedence forests (in the supplementary material up to manuscript v2.3) | `forest_fixing.py`, then `forest_fixing_table.py` | `forest_fixing.csv` | about 1 min |
| MineLib: screening of the ten instances (fixing by every method, HiGHS dual) | `minelib_screening.py <instance> --grid-only [--highs]` | `minelib_screening/`, `minelib_screening_highs/` | about 2 h in all; with `--highs` about 14 h, up to 40 min per case |
| MineLib: fixing campaign, 750 runs: 552 executed, 198 reconstructed (two tables and text) | `campaign/run_campaign.sh all`, then `campaign/tables.py` | `campaign/results/` | about 12 h with 6 runs at once (552 Gurobi runs) |
| figures | `make_figures.py` | all of the above | seconds |

The arguments of every script are in the [`Makefile`](../Makefile). The
protocol of the campaign is in
[`experiments/campaign/config.json`](../experiments/campaign/config.json) and
its aggregation rules are in
[`experiments/campaign/stats.py`](../experiments/campaign/stats.py).

## What depends on the machine

The times above are those of the recorded runs, on the machines of
[`ENVIRONMENT.md`](../experiments/results/ENVIRONMENT.md); they will differ on
other machines. The results are of four kinds.

- **Exact quantities.** The canonical sequence, the LP values, the regions,
  the inseparability classes, the dimensions of the faces, the canonical and
  strongest reduced costs, the macroitem heuristic bound and the variables
  fixed for a given lower bound are properties of the instance and do not
  depend on the machine. In the MineLib experiments the canonical sequence,
  the heuristic bound and every fixing decision are certified in exact
  arithmetic.
- **Certified integer optima.** An integer optimum is reported as optimal only
  when a Gurobi run proves it at zero gap. Every reported solution is checked
  against the capacity and every precedence (in exact arithmetic in the MineLib
  campaign), and `bb_fixing.py` checks that its variants reach the same
  optimal value.
- **Runs at the time limit.** The running times, whether a run finishes
  within the limit, and the incumbent and bound of an unsolved run depend on
  the machine, the seed and the load. So do the campaign aggregates and the
  strong lower bound, the best incumbent of three configurations.
- **Solver duals.** The reduced costs of the dual optimum returned by HiGHS,
  and the variables they fix, depend on the solver version and on the order of
  the variables and constraints.

[Home](../README.md) · [Architecture](architecture.md) · **Reproducing** · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Reproducing the results

## Installation

```bash
git clone https://github.com/fabiofurini/pckp-optimal-faces && cd pckp-optimal-faces
pip install -e ".[fast,test]"     # numpy, scipy, OR-Tools and igraph max flow, pytest
pip install -e ".[figures]"        # matplotlib, only to regenerate the figures
pip install gurobipy               # only for the experiments that solve the integer problem
./get_instances.sh                 # instances -> instances_raw/, checksummed
python -m pytest                   # mathematical and engine tests, about a minute; no solver needed
```

The package needs Python 3.10 or later. The C++ engine is compiled with
`g++ -O3` the first time it is used; the library goes to `~/.cache/macroitems`,
or to `$MACROITEMS_CPP` if it is set.

The exact environment of the MineLib experiments (Python 3.10.12, g++ 11.4,
every package version) is in
[`requirements-experiments.txt`](../requirements-experiments.txt):

```bash
python3.10 -m venv .venv && .venv/bin/pip install -r requirements-experiments.txt
.venv/bin/pip install -e . --no-deps
```

## Instances and licences

The code of this repository is under the MIT licence ([`LICENSE`](../LICENSE)).
The instances are not ours, are not covered by that licence, and keep the
terms of their authors. `./get_instances.sh` gets them and checks every file
against [`tools/minelib_sha256.txt`](../tools/minelib_sha256.txt) and
[`tools/pckp_sha256.txt`](../tools/pckp_sha256.txt).

- **PCKP benchmark** (23 instances, telecom A–K and mining L–W). Boland,
  Bley, Fricke, Froyland and Sotirov, *Clique-based facets for the precedence
  constrained knapsack problem*, Math. Program. 133 (2012); also used by
  Espinoza, Goycoolea and Moreno, Discrete Appl. Math. 194 (2015). The official
  record, at the University of Newcastle
  ([Figshare 29017238](https://openresearch.newcastle.edu.au/articles/dataset/Precedence_constrained_knapsack_problem_data_instances/29017238)),
  is marked *all rights reserved*, so the files are not redistributed here:
  the script downloads them from that record and writes the `.lp.dat` files
  read by the experiments from the official `.lp` files
  ([`tools/pckp_dat_from_lp.py`](../tools/pckp_dat_from_lp.py)). On the ten
  telecom instances A–J the result is byte for byte the file used in our
  runs; on the other 13 it is the same instance with the items numbered as in
  the `.lp` file. LP values, optima and the numbers of fixed variables do not
  depend on the numbering.
- **MineLib** (ten open-pit instances). Espinoza, Goycoolea, Moreno and
  Newman, *MineLib: a library of open pit mining problems*, Ann. Oper. Res.
  206 (2013), <https://mansci-web.uai.cl/minelib/>, licensed by its authors
  under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The
  script downloads the ten instances, unmodified, from the archive attached
  to [release v1.2.1](https://github.com/fabiofurini/pckp-optimal-faces/releases/tag/v1.2.1),
  with the licence notice. To take them from the MineLib page instead, put
  the `.blocks`, `.prec`, `.upit` and `.cpit` files in `instances_raw/minelib/`
  and run `./get_instances.sh --verify`.

## Commands

```bash
make test       # the tests
make check      # the frozen code is unchanged, and every table is reproduced from the raw results
make tables     # regenerate experiments/results/tables/ (no solver)
make figures    # regenerate experiments/results/figures/ (matplotlib)

make experiments              # all the experiments below (Gurobi licence; about two days)
make experiments-benchmark    #   PCKP benchmark and random forests (Gurobi)
make experiments-screening    #   MineLib screening, with and without HiGHS (no Gurobi)
make experiments-campaign     #   MineLib fixing campaign, 750 runs (Gurobi; JOBS=6 runs at once)
```

Regenerating the tables and the figures reads the raw results and never runs
a solver. Every table, figure and number of the computational section comes
from the files in `experiments/results/` and `experiments/campaign/results/`,
through these commands; none is typed by hand.

The `experiments-*` targets write only under `rerun/` (`make experiments
RERUN=dir` to choose another directory): the published results are never
overwritten. Each target ends with the tables of the rerun in `rerun/tables/`,
to compare with `experiments/results/tables/`. The campaign driver is
resumable: a run already in `rerun/campaign/runs.jsonl` is skipped.

## Experiment by experiment

| in the paper | command | raw results | time |
|---|---|---|---|
| PCKP benchmark: faces and fixing (table and text) | `literature_fixing.py`, then `literature_fixing_table.py` | `literature_fixing.csv` | ~15 min |
| PCKP benchmark: time of the strongest reduced costs | `rc_timing.py` | `rc_timing.csv` | ~4 min |
| PCKP benchmark: Gurobi with and without fixing (text) | `bb_fixing.py`, then `bb_table.py` | `bb_fixing.csv` | ~30 min |
| random precedence forests (supplementary material) | `forest_fixing.py`, then `forest_fixing_table.py` | `forest_fixing.csv` | ~2 min |
| MineLib: screening of the ten instances (fixing by every method, HiGHS dual) | `minelib_screening.py <instance> --grid-only [--highs]` | `minelib_screening/`, `minelib_screening_highs/` | minutes per instance; with `--highs` up to 30 min per case |
| MineLib: fixing campaign (two tables and text; supplement) | `campaign/run_campaign.sh all`, then `campaign/tables.py` | `campaign/results/` | 12 h with 6 runs in parallel |
| first MineLib campaign (release v1.1.0, superseded; tables of `main.tex`) | `minelib_fixing.sh`, then `minelib_fixing_table.py` | `minelib_fixing.jsonl` | ~43 h of runs, ~6 h with 8 in parallel |
| figures | `make_figures.py` | all of the above | seconds |

The arguments of every script are in the [`Makefile`](../Makefile). The
protocol of the campaign is in
[`experiments/campaign/config.json`](../experiments/campaign/config.json) and
its aggregation rules are in
[`experiments/campaign/stats.py`](../experiments/campaign/stats.py).

Timings depend on the machine; the machines and software versions are in
[`ENVIRONMENT.md`](../experiments/results/ENVIRONMENT.md). The values do not
depend on the machine: LP values, optima and fixed variables are exact, and
each script checks that all its variants reach the same optimum.

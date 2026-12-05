[Home](../README.md) · [Architecture](architecture.md) · **Reproducing** · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Reproducing the results

## Installation

```bash
git clone https://github.com/fabiofurini/pckp-optimal-faces && cd pckp-optimal-faces
pip install -e ".[fast,test]"     # numpy, scipy, OR-Tools and igraph max flow, pytest
pip install -e ".[figures]"        # matplotlib, only to regenerate the figures
pip install gurobipy               # only for the experiments that solve the integer problem
./get_instances.sh                 # instances -> instances_raw/
python -m pytest                   # mathematical and engine tests, about a minute; no solver needed
```

The package needs Python 3.10 or later.

The C++ engine is compiled with `g++ -O3` the first time it is used. The
library goes to `~/.cache/macroitems`, or to `$MACROITEMS_CPP` if it is set.
Both editable and normal installs work.

## Instances

The instances are not ours and are used unmodified.

- **PCKP benchmark:** Boland et al. (2012) and Espinoza et al. (2015).
- **MineLib:** Espinoza, Goycoolea, Moreno and Newman (2013),
  <https://mansci-web.uai.cl/minelib/>.

`./get_instances.sh` downloads the archive attached to
[release v1.0.0](https://github.com/fabiofurini/pckp-optimal-faces/releases/tag/v1.0.0)
of this repository (`ATTRIBUTION.txt` inside it names the authors), checks its
SHA-256 and unpacks it into `instances_raw/`.

The MineLib files can also be taken from their original source: put the
`.blocks`, `.prec`, `.upit` and `.cpit` files of the ten instances in
`instances_raw/minelib/` and run `./get_instances.sh --verify`, which compares
them with the checksums of the files used in the experiments
([`tools/minelib_sha256.txt`](../tools/minelib_sha256.txt)).

## Commands

```bash
make test       # the tests
make check      # the frozen code is unchanged, and every table is reproduced from the raw results
make tables     # regenerate experiments/results/tables/ (no solver)
make figures    # regenerate experiments/results/figures/ (matplotlib)
make experiments   # rerun the experiments of the paper (Gurobi licence; about a day)
```

Regenerating the tables and the figures reads the raw results and never reruns
a solver.

Every table, figure and number of the computational section comes from the
files in `experiments/results/`, through these commands. None is typed by hand.

## Experiment by experiment

| in the paper | command | raw results | time |
|---|---|---|---|
| PCKP benchmark: faces and fixing (table and text) | `literature_fixing.py`, then `literature_fixing_table.py` | `literature_fixing.csv` | ~15 min |
| PCKP benchmark: time of the strongest reduced costs | `rc_timing.py` | `rc_timing.csv` | ~4 min |
| PCKP benchmark: Gurobi with and without fixing (text) | `bb_fixing.py`, then `bb_table.py` | `bb_fixing.csv` | ~30 min |
| random precedence forests (supplementary material) | `forest_fixing.py`, then `forest_fixing_table.py` | `forest_fixing.csv` | ~2 min |
| MineLib: screening of the ten instances (fixing by every method, HiGHS dual) | `minelib_screening.py <instance> [--highs]` | `minelib_screening/`, `minelib_screening_highs/` | minutes per instance; with `--highs` up to 30 min per case |
| MineLib: fixing campaign (two tables and text; supplement) | `campaign/run_campaign.sh all`, then `campaign/tables.py` | `campaign/results/` | 12 h with 6 runs in parallel |
| first MineLib campaign (release v1.1.0, superseded; tables of `main.tex`) | `minelib_fixing.sh`, then `minelib_fixing_table.py` | `minelib_fixing.jsonl` | ~43 h of runs, ~6 h with 8 in parallel |
| figures | `make_figures.py` | all of the above | seconds |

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

# MineLib fixing campaign: 50 cases x 5 configurations x 3 seeds
export MINELIB=$PWD/instances_raw/minelib
PYTHON=python JOBS=6 bash experiments/campaign/run_campaign.sh all   # phase 1, certified Strong LB, phase 2
python experiments/campaign/tables.py --out experiments/results/tables --prefix campaign_
```

For the exact arguments of every table script, see
[`tools/check_tables.py`](../tools/check_tables.py): it regenerates the tables
in a temporary directory and compares them with `experiments/results/tables/`.

The campaign driver is resumable: a run already in
`experiments/campaign/results/runs.jsonl` is skipped. `make experiments`
starts from an empty results directory. The protocol is in
[`experiments/campaign/config.json`](../experiments/campaign/config.json) and
the aggregation rules are in
[`experiments/campaign/stats.py`](../experiments/campaign/stats.py).

Timings depend on the machine; the machines and software versions are in
[`ENVIRONMENT.md`](../experiments/results/ENVIRONMENT.md). The values do not
depend on the machine: LP values, optima and fixed variables are exact, and
each script checks that all its variants reach the same optimum.

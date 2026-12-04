# Macroitems and optimal faces in the precedence-constrained knapsack LP relaxation

[![ci](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml/badge.svg)](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/fabiofurini/pckp-optimal-faces)](https://github.com/fabiofurini/pckp-optimal-faces/releases)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**Valerio Dose, Fabio Furini, Marco Locatelli** · replication package of the paper

The LP relaxation of the precedence-constrained knapsack problem (PCKP) is
solved by parametric maximum closure. The *canonical macroitems* give the
optimal solution at every capacity and a canonical dual certificate, and they
describe both optimal faces. As a consequence, the strongest reduced cost of an
item over the whole dual optimal face is a closure problem. This repository
contains the code, the tests, the instances and the raw results of the paper.
It computes these reduced costs with an incremental maximum-flow engine in C++
and uses them to fix variables before an integer programming solver. The values
are exact, or valid lower bounds when they exceed 64 bits.

## Key results

- **Speed.** The strongest reduced costs of all items of the 23 benchmark
  instances take 2.3 s in total. Solving one maximum closure per item takes
  125 s.
- **Fixing power.** Against the integer optimum, they fix 38–95 % of the null
  region on the telecommunication instances. The dual optimum returned by
  HiGHS fixes at most 3.7 %.
- **Hard open-pit instances.** The comparison uses 24 MineLib cases, run with
  Gurobi 13 on one thread with a 1800 s limit and 3 seeds.
  - Fixing with the macroitem heuristic, which needs no search, raises the
    solved runs from 52 to 58 of 72.
  - It lowers the shifted geometric mean of the times from 450 s to 185 s.
  - With the best known value as the lower bound, which is a benchmark and not
    an autonomous method, the mean falls to 123 s.
  - Fixing does not help on every case:
    [details](docs/experiments.md#hard-minelib-instances).

<p align="center"><img src="experiments/results/figures/minelib_times.svg" width="720" alt="Gurobi time per MineLib case, with and without fixing"></p>

## Documentation

| page | contents |
|---|---|
| [Architecture](docs/architecture.md) | the algorithmic framework, where each part lives, the provenance of the frozen code |
| [Reproducing](docs/reproducing.md) | installation, the instances, the commands for every table, figure and experiment |
| [Experiments and results](docs/experiments.md) | protocols, summary results and the five figures |
| [Statements and tests](docs/correspondence.md) | each statement of the paper, the code that implements it and the test that checks it |
| [C++ engine](docs/engine.md) | the incremental maximum-flow engine, its integer scaling, its measured times |

## Quick start

```bash
git clone https://github.com/fabiofurini/pckp-optimal-faces && cd pckp-optimal-faces
pip install -e ".[fast,test]"
./get_instances.sh    # benchmark and MineLib instances, checksummed
make test             # the mathematical and engine tests, no solver needed
make check            # the frozen code is unchanged and every table is reproduced
```

## Citation and licence

If you use this software, please cite the paper (see [`CITATION.cff`](CITATION.cff)).
The code is under the MIT licence ([`LICENSE`](LICENSE)). The instances belong
to their authors and are redistributed unmodified
([attribution](docs/reproducing.md#instances)). Gurobi is not included.

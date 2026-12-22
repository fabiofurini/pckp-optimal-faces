# The dual optimal face of the precedence-constrained knapsack LP relaxation: structure and reduced-cost fixing

[![ci](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml/badge.svg)](https://github.com/fabiofurini/pckp-optimal-faces/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/fabiofurini/pckp-optimal-faces)](https://github.com/fabiofurini/pckp-optimal-faces/releases)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

**[Explore the interactive website ↗](https://fabiofurini.github.io/pckp-optimal-faces/)**: the ideas of the paper on an example you can change, ten MineLib instances with their macroitems and best plans, and every result in sortable tables.

Replication package of the paper *The dual optimal face of the precedence-constrained
knapsack LP relaxation: structure and reduced-cost fixing* by
**[Valerio Dose](https://research.uniroma1.it/researcher/aec4b08603a8f9aa932dff2b203bf2fee6de0a9699bd3540d70af6dd)**
(Sapienza University of Rome),
**[Fabio Furini](https://research.uniroma1.it/researcher/cd5c5d59189a3b16b8f0d51b4565cf33b30c99e8882ce25737b89370)**
(Sapienza University of Rome) and
**[Marco Locatelli](https://personale.unipr.it/en/ugovdocenti/person/17378)**
(University of Parma).

The LP relaxation of the precedence-constrained knapsack problem (PCKP) is
solved by parametric maximum closure. The *canonical macroitems* give the
canonical optimal solution at every capacity and a canonical dual certificate;
at nondegenerate capacities they describe both optimal faces. As a consequence,
the strongest reduced cost of an item over the whole dual optimal face is the
value of a closure problem.

This repository contains the code, the tests, the raw results and the tables
of the paper, and a script that downloads the instances from their sources and
checks them (the PCKP benchmark is not redistributed). The strongest reduced
costs are computed by an incremental maximum-flow engine in C++: one maximum
flow per region, then one augmentation per item in its residual network. The
standard engine works on 64-bit integers and returns exact values; when the
scaled data do not fit 64 bits it stops with an error. The certified fixing
used on MineLib runs the same engine on 128-bit integers, with every decision
taken in exact rational arithmetic; if the scaled data exceeded 2^120 it would
round them conservatively, so that the values remain valid lower bounds (no
rounding was needed on the MineLib cases). The fixed variables are then
passed to an integer programming solver.

## Key results

Version 3.2 of the paper; raw results and machines in
[`experiments/campaign_v32/`](experiments/campaign_v32).

- **Speed.** The strongest reduced costs of all items of the 23 benchmark
  instances take 3.0 s in total. Solving one maximum closure per item takes
  155 s (Intel Core i5-14500T).
- **Fixing power.** Against the integer optimum, they fix 38–95 % of the null
  region on the telecommunication instances. The dual optimal solution returned by
  HiGHS fixes at most 3.7 %.
- **Fixing before the solver.** On 40 open-pit cases (eight MineLib instances
  at five capacities; Gurobi 13, one thread, 600 s end to end, 2 seeds, i5-14500T),
  with the macroitem heuristic as lower bound:
  - the ultimate pit, the closure-weight test and the strongest reduced costs fix
    65.9 % of the variables, against 58.8 % with block pegging in place of the
    strongest reduced costs;
  - the shifted geometric mean of Gurobi's times falls from 149.1 s to 67.4 s
    (speedup 2.21), against 80.2 s with block pegging (a factor of 1.19);
  - the fixing does not pay off on the cases that Gurobi solves in a few
    seconds: [details](experiments/campaign_v32/README.md).
- **HiGHS** (separate experiment on an Intel Core i7-12700). On the 33 of 40 cases
  in which HiGHS solves the LP within 1800 s, the reduced costs of its dual
  optimal solution fix 7.8 % of the variables, the strongest ones 53.8 %.

## Documentation

| page | contents |
|---|---|
| [Architecture](docs/architecture.md) | the algorithmic framework, where each part lives, the provenance of the frozen code |
| [Reproducing](docs/reproducing.md) | installation, the instances, the commands for every table, figure and experiment |
| [Experiments and results](docs/experiments.md) | protocols and summary results |
| [Experiments of version 3.2](experiments/campaign_v32/README.md) | the two machines, the classical fixing techniques, the campaign of the submitted version |
| [Statements and tests](docs/correspondence.md) | each statement of the paper, the code that implements it and the test that checks it |
| [C++ engine](docs/engine.md) | the incremental maximum-flow engine, its integer scaling, its measured times |
| [Website](https://fabiofurini.github.io/pckp-optimal-faces/) | static site in [`site/`](site), published by GitHub Pages; its data are written by `tools/build_site_data.py` from the raw results (nothing is rerun) |

## Quick start

```bash
git clone --branch v1.2.0 --depth 1 https://github.com/fabiofurini/pckp-optimal-faces
cd pckp-optimal-faces  # release v1.2.0, the one cited by the paper
pip install -e ".[fast,test]"
./get_instances.sh    # benchmark and MineLib instances from their sources, checksummed
make test             # the mathematical and engine tests, no solver needed
make check            # the frozen code is unchanged and every table is reproduced
```

## Citation and licence

If you use this software, please cite the paper (see [`CITATION.cff`](CITATION.cff)).
The code is under the MIT licence ([`LICENSE`](LICENSE)). The instances are not
covered by it: they belong to their authors and keep their terms (MineLib: CC BY-SA
3.0; PCKP benchmark: downloaded from its official record, not redistributed); see
[instances and licences](docs/reproducing.md#instances-and-licences). Gurobi is not
included.

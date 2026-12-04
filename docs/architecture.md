[Home](../README.md) · **Architecture** · [Reproducing](reproducing.md) · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Architecture

![Algorithmic framework of the replication package](architecture.svg)

## What is where

| | where |
|---|---|
| canonical macroitem sequence, LP at any capacity, canonical dual | [`macroitems/path.py`](../macroitems/path.py), [`macroitems/closure.py`](../macroitems/closure.py) |
| strongest reduced costs over the dual optimal face, reference implementation (one maximum closure per item) | [`macroitems/dual.py`](../macroitems/dual.py) |
| the same, fast, in C++ (*Implementation* paragraph of the paper; [details](engine.md)) | [`macroitems/cpp/rc_engine.cpp`](../macroitems/cpp/rc_engine.cpp), called through [`macroitems/fastrc.py`](../macroitems/fastrc.py) |
| optimal faces, inseparability classes | [`macroitems/faces.py`](../macroitems/faces.py), [`macroitems/classes.py`](../macroitems/classes.py) |
| algorithms on precedence forests | [`macroitems/forests.py`](../macroitems/forests.py) |
| macroitem integer heuristic (the lower bound of fixing) | [`macroitems/stats.py`](../macroitems/stats.py) |
| tests of the statements, of the running example, of the C++ engine against the reference and brute force, numerical boundary cases | [`tests/`](../tests/) ([which test checks which statement](correspondence.md)) |
| experiment scripts | [`experiments/`](../experiments/) |
| raw results, one row per run | [`experiments/results/`](../experiments/results/) (machines and versions: [`ENVIRONMENT.md`](../experiments/results/ENVIRONMENT.md)) |
| LaTeX tables and quoted numbers, generated from the results | [`experiments/results/tables/`](../experiments/results/tables/) |
| figures, generated from the results | [`experiments/results/figures/`](../experiments/results/figures/) |
| integrity checks (frozen code, tables) | [`tools/verify_snapshot.py`](../tools/verify_snapshot.py), [`tools/check_tables.py`](../tools/check_tables.py) |

## Provenance of the code

The algorithms are developed in a separate, private development repository. The files listed in
[`SNAPSHOT.json`](../SNAPSHOT.json) are a verbatim, frozen copy of that
repository at the commit recorded there: the `macroitems` package, its C++
engine and the mathematical tests. The manifest records the SHA-256 of every
file.

These files must not be edited here. `python tools/verify_snapshot.py` checks
that they are unchanged, and the CI runs it.

Everything else belongs to this package: the experiments, the results, and
the generators of tables and figures. Nothing in it needs access to another
repository.

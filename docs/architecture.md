[Home](../README.md) · **Architecture** · [Reproducing](reproducing.md) · [Experiments and results](experiments.md) · [Statements and tests](correspondence.md) · [C++ engine](engine.md)

# Architecture

![Algorithmic framework of the replication package](architecture.svg)

## What is where

| | where |
|---|---|
| canonical macroitem sequence, LP at any capacity, canonical dual | [`macroitems/path.py`](../macroitems/path.py), [`macroitems/closure.py`](../macroitems/closure.py) |
| strongest reduced costs over the dual optimal face, reference implementation (one maximum closure per item) | [`macroitems/dual.py`](../macroitems/dual.py) |
| the same, fast, in C++: one maximum flow per region, then one augmentation per item in its residual network (Section 5.1 of the paper, `sec:implementation`; [details](engine.md)) | [`macroitems/cpp/rc_engine.cpp`](../macroitems/cpp/rc_engine.cpp), called through [`macroitems/fastrc.py`](../macroitems/fastrc.py) |
| certified reduced-cost fixing: exact certificate of the canonical sequence, exact heuristic bound, fixing by canonical or strongest reduced costs (`full`, `selective`, `threshold`), 128-bit engine ([details](engine.md#certified-fixing-macroitemsfixingpy)) | [`macroitems/fixing.py`](../macroitems/fixing.py) |
| optimal faces, inseparability classes | [`macroitems/faces.py`](../macroitems/faces.py), [`macroitems/classes.py`](../macroitems/classes.py) |
| algorithms on precedence forests | [`macroitems/forests.py`](../macroitems/forests.py) |
| macroitem integer heuristic (the lower bound of fixing) | [`macroitems/stats.py`](../macroitems/stats.py); in exact arithmetic, `fixing.exact_heuristic` |
| tests of the statements, of the running example, of the C++ engine against the reference and brute force, numerical boundary cases | [`tests/`](../tests/) ([which test checks which statement](correspondence.md)) |
| experiment scripts | [`experiments/`](../experiments/) |
| MineLib fixing campaign: protocol, driver, aggregation rules, table generator, raw results and certified incumbents | [`experiments/campaign/`](../experiments/campaign/) |
| raw results, one row per run | [`experiments/results/`](../experiments/results/), [`experiments/campaign/results/`](../experiments/campaign/results/) (machines and versions: [`ENVIRONMENT.md`](../experiments/results/ENVIRONMENT.md)) |
| LaTeX tables and quoted numbers, generated from the results | [`experiments/results/tables/`](../experiments/results/tables/) |
| figures, generated from the results | [`experiments/results/figures/`](../experiments/results/figures/) |
| integrity checks (frozen code, tables) | [`tools/verify_snapshot.py`](../tools/verify_snapshot.py), [`tools/check_tables.py`](../tools/check_tables.py) |

## Provenance of the code

The algorithms are developed in a separate, private development repository. The files listed in
[`SNAPSHOT.json`](../SNAPSHOT.json) are a verbatim, frozen copy of that
repository at the commit recorded there: the `macroitems` package, its C++
engine, the mathematical tests, and the MineLib screening and fixing campaign
(scripts and raw results), which were run in that repository. The manifest
records the SHA-256 of every file, so that `make snapshot` checks the copy
without access to the development repository, which is not needed for any
use of this package.

These files must not be edited here. `python tools/verify_snapshot.py` checks
that they are unchanged, and the CI runs it.
Because they are verbatim, some comments in them use the labels of the
development repository: "release v1.1.0" (the source of the stored lower
bounds in `experiments/campaign/stored_bounds.tsv`), a first selection of 19
cases (`experiments/campaign/cases_selection_v1.tsv`, replaced by the 50 cases
of `cases.tsv` before the campaign was run), and statement labels of earlier
drafts of the manuscript in test comments. The correspondence with the
manuscript is given in [`correspondence.md`](correspondence.md).

Everything else belongs to this package: the other experiments, their
results, and the generators of tables and figures. Nothing in it needs access to another
repository.

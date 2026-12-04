"""macroitems: the LP relaxation of the precedence-constrained knapsack problem
through parametric maximum closure (canonical macroitem sequence, LP at a
capacity by a Newton search on the weight price, canonical dual certificate,
optimal-face dimensions), with LP-solver baselines (HiGHS, Gurobi, CPLEX) behind
one interface, for verification and timing."""
from .instance import (Instance, bipartite, layered_grid, out_tree, random_dag,
                       read_minelib_upit, running_example, with_ties)
from .closure import ClosureSolver, max_closure, is_closure
from .path import canonical_path, solve_capacity, solution_from_path, canonical_dual, canonical_reduced_costs
from .faces import face_dimensions, minimal_tight_sets
from .classes import SplitStructure, split_structure, count_linear_extensions
from .forests import (is_forest, forest_min_closed, forest_reduced_costs, forest_split_structure,
                      hook_length_count)

__version__ = "0.3.0"

# The LP-solver baselines (macroitems.lp) and the optional 'pseudoflow' path
# (macroitems.pseudoflow_path; disabled: the public implementation misses
# breakpoints) are imported on first use, so that the core does not need them.
_LAZY = {name: "lp" for name in ("LPResult", "LPBackend", "solve_lp", "available_lp_backends",
                                 "get_lp_backend", "HighsBackend", "ScipyBackend", "GurobiBackend",
                                 "CplexBackend")}
_LAZY.update(canonical_path_pseudoflow="pseudoflow_path", pseudoflow_available="pseudoflow_path")


def __getattr__(name):
    if name in _LAZY:
        import importlib
        return getattr(importlib.import_module(f".{_LAZY[name]}", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


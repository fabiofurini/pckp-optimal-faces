"""macroitems (paper edition): the code of the paper "Macroitems and optimal
faces in the precedence-constrained knapsack LP relaxation" (V. Dose,
F. Furini, M. Locatelli).

The LP relaxation of the precedence-constrained knapsack problem through
parametric maximum closure: canonical macroitem sequence, LP at any capacity,
canonical dual certificate, strongest reduced costs over the dual optimal face
(cpp/rc_engine.cpp through macroitems.fastrc), optimal-face dimensions and
the forest case."""
from .instance import (Instance, bipartite, layered_grid, out_tree, random_dag,
                       read_minelib_upit, running_example, with_ties)
from .closure import ClosureSolver, max_closure, is_closure
from .path import canonical_path, solve_capacity, solution_from_path, canonical_dual, canonical_reduced_costs
from .faces import face_dimensions, minimal_tight_sets
from .classes import SplitStructure, split_structure, count_linear_extensions
from .forests import (is_forest, forest_min_closed, forest_reduced_costs, forest_split_structure,
                      hook_length_count)

__version__ = "1.0.0"

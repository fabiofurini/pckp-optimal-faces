# Preliminary MineLib runs (case selection)

These runs chose the hard cases of `../../minelib_cases.tsv`. They are kept
for provenance and are **not** part of the reported results. They used an
earlier protocol: the heuristic value was passed to Gurobi as a cutoff
(`lb + 0.5` on integer data), and the time limit was 300 s, or 1800 s for
`bb1800_cutoff_partial`, which stopped early. Two variants were run: `base`,
the full model, and `best`, fixing with the strongest reduced costs against
the heuristic.

| file | content |
|---|---|
| `bb300.jsonl` | 300 s runs on the screened MineLib, PCKP and generated cases (`collection` field) |
| `sweep300.jsonl` | 300 s runs at additional capacities of p4hd, kd, w23, zuck and mclaughlin |
| `bb1800_cutoff_partial.jsonl` | first runs of a 1800 s attempt with cutoff, stopped |

The strong lower bound of `mclaughlin_limit f0.05` in `minelib_cases.tsv` is
the best incumbent of these runs, because every run of the final experiment
on that case ran out of memory.

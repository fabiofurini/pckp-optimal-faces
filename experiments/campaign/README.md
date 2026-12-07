# MineLib fixing campaign

Does reduced-cost fixing before the solver make Gurobi faster on open-pit instances, and does
it matter which reduced costs are used?

**Cases** (`cases.tsv`). The ten MineLib instances of the screening
(`../minelib_screening.py`), each at the capacities floor(alpha * w(M_q)) for alpha in
{0.05, 0.10, 0.25, 0.50, 0.75}: 50 cases. The tables of the paper report the eight instances
with more than 10 000 items; `../results/tables/campaign_tables.md` reports all ten.

**Configurations.** `BASE` (Gurobi on the full model); `RC-H` and `BEST-H` (fixing by the
canonical and by the strongest reduced costs, lower bound = macroitem heuristic); `RC-S` and
`BEST-S` (the same with the Strong LB, the best phase-1 incumbent certified in exact
arithmetic). Three seeds: 750 runs.

**Protocol** (`config.json`). One thread, zero gap, 6 GB, no start solution, no cutoff; budget
of 1800 s end to end, preprocessing included.

| file | role |
|---|---|
| `run.py` | one run (instance, capacity, configuration, seed); one JSON line |
| `run_campaign.sh` | driver: phase 1, certification of the incumbents, phase 2 (resumable) |
| `certify_incumbents.py` | Strong LB = best phase-1 incumbent, checked in exact arithmetic; its cost apart |
| `stats.py` | outcomes, aggregation rules, reconstruction of the runs with an empty fixing set |
| `tables.py` | tables and macros of the paper, and `campaign_tables.md`, from the raw results |
| `stored_bounds.tsv` | lower bounds of release v1.1.0, reported only when a certified solution attains them |
| `results/runs.jsonl` | one line per run: status, times, fixing, trajectory of incumbent and bound, commit, versions |
| `results/strong_lb.tsv` | the certified Strong LB of every case and the time at which phase 1 found it |
| `results/solutions/` | final incumbent of every run (packed bit vector), input of the certification |
| `results/memory.log` | available memory and swap, every 30 s |

    # rerun into a separate directory (the published results/ are never touched)
    CAMPAIGN_RESULTS=/path/to/rerun MINELIB=/path/to/minelib PYTHON=python JOBS=6 \
        bash experiments/campaign/run_campaign.sh all
    python experiments/campaign/tables.py --runs /path/to/rerun/runs.jsonl \
        --strong /path/to/rerun/strong_lb.tsv --out /path/to/rerun/tables --prefix campaign_
    # tables of the published results
    python experiments/campaign/tables.py --out experiments/results/tables --prefix campaign_

**History.** The first selection had 19 cases chosen by the rule of `../minelib_select.py`
(`cases_selection_v1.tsv`), with capacities that differed from instance to instance. The
authors replaced it with the uniform grid on 2026-12-04. All the runs reported here were made
after that decision, in one campaign (2026-12-04 19:54 to 2026-12-05 07:50), with the code of
one commit (field `commit` of `runs.jsonl`, tag `campaign-final-v2`). Later commits changed
only the layout of the generated tables, the documentation, the default instance path and
the choice of the output directory (`CAMPAIGN_RESULTS`).

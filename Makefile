# Reproduction targets of the replication package.  Only `experiments` runs
# Gurobi; every other target works from the raw results in experiments/results.
PYTHON ?= python

.PHONY: test snapshot tables figures check experiments

test:                       ## mathematical and engine tests (no solver needed)
	$(PYTHON) -m pytest -q

snapshot:                   ## the frozen library files are unchanged
	$(PYTHON) tools/verify_snapshot.py

tables:                     ## LaTeX tables and macros of the paper, from the raw results
	cd experiments && $(PYTHON) forest_fixing_table.py results/forest_fixing.csv \
	    --rows results/tables/forest_fixing.tex --macros results/tables/forest_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) literature_fixing_table.py results/literature_fixing.csv \
	    --rc-timing results/rc_timing.csv \
	    --rows results/tables/literature_fixing.tex --macros results/tables/literature_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) bb_table.py results/rc_timing.csv results/bb_fixing.csv \
	    --rows results/tables/bb_fixing.tex --macros results/tables/bb_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) minelib_fixing_table.py results/minelib_fixing.jsonl \
	    --summary results/tables/minelib_fixing_summary.tex --rows results/tables/minelib_fixing.tex \
	    --seeds results/tables/minelib_fixing_seeds.tex --macros results/tables/minelib_fixing_macros.tex > /dev/null

figures:                    ## SVG figures, from the raw results (needs matplotlib)
	$(PYTHON) experiments/make_figures.py

check: snapshot             ## tables regenerated in a temporary directory equal the committed ones
	$(PYTHON) tools/check_tables.py

experiments:                ## rerun every experiment (Gurobi licence; about two days in total)
	$(PYTHON) experiments/forest_fixing.py --out experiments/results/forest_fixing.csv
	$(PYTHON) experiments/literature_fixing.py --out experiments/results/literature_fixing.csv
	$(PYTHON) experiments/rc_timing.py --out experiments/results/rc_timing.csv
	$(PYTHON) experiments/bb_fixing.py --variants base,best --worker-cap-gb 8 --mem-limit-gb 4 \
	    --out experiments/results/bb_fixing.csv
	OUT=experiments/results/minelib_fixing.jsonl bash experiments/minelib_fixing.sh
	$(MAKE) tables

# Reproduction targets of the replication package.  Only the experiments-* targets run
# experiments; every other target works from the raw results in experiments/results.
PYTHON ?= python

MINELIB ?= $(CURDIR)/instances_raw/minelib
# PCKP benchmark with the item numbering of our runs, written by ./get_instances.sh
# (instances_raw/pckp_benchmark has the numbering of the official .lp files).
INSTANCES ?= $(CURDIR)/instances_raw/pckp_benchmark_runs
JOBS ?= 6
RERUN ?= rerun
MINELIB_NAMES := $(shell cut -f1 experiments/campaign/cases.tsv | grep '^[a-z]' | sort -u)

.PHONY: test snapshot tables figures check experiments experiments-benchmark \
        experiments-screening experiments-campaign experiments-v1.1.0

# Every target runs serially, also under `make -j`: the experiments measure running times
# and must not share the machine, and the campaign tables read the screening results, so
# `make experiments` runs benchmark, screening and campaign one after the other, in this
# order.  The campaign has its own parallelism, JOBS runs at once.
.NOTPARALLEL:

test:                       ## mathematical and engine tests (no solver needed)
	$(PYTHON) -m pytest -q

snapshot:                   ## the frozen library files are unchanged
	$(PYTHON) tools/verify_snapshot.py

tables:                     ## LaTeX tables and macros of the paper, from the raw results
	$(PYTHON) experiments/forest_fixing_table.py experiments/results/forest_fixing.csv \
	    --rows experiments/results/tables/forest_fixing.tex \
	    --macros experiments/results/tables/forest_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) literature_fixing_table.py results/literature_fixing.csv \
	    --rc-timing results/rc_timing.csv \
	    --rows results/tables/literature_fixing.tex --macros results/tables/literature_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) bb_table.py results/rc_timing.csv results/bb_fixing.csv \
	    --rows results/tables/bb_fixing.tex --macros results/tables/bb_fixing_macros.tex > /dev/null
	cd experiments && $(PYTHON) minelib_fixing_table.py results/minelib_fixing.jsonl \
	    --summary results/tables/minelib_fixing_summary.tex --rows results/tables/minelib_fixing.tex \
	    --seeds results/tables/minelib_fixing_seeds.tex --macros results/tables/minelib_fixing_macros.tex > /dev/null
	$(PYTHON) experiments/campaign/tables.py --out experiments/results/tables --prefix campaign_

figures:                    ## SVG figures, from the raw results (needs matplotlib)
	$(PYTHON) experiments/make_figures.py

check: snapshot             ## tables regenerated in a temporary directory equal the committed ones
	$(PYTHON) tools/check_tables.py

# Reruns.  Everything is written under $(RERUN)/ (default: rerun/); the published results in
# experiments/results and experiments/campaign/results are never read for writing.  Each target
# ends with the tables of the rerun in $(RERUN)/tables, to compare with experiments/results/tables.

experiments: experiments-benchmark experiments-screening experiments-campaign  ## all the experiments of the paper (about two days)

experiments-benchmark:      ## PCKP benchmark and random forests (Gurobi; about a day)
	mkdir -p $(RERUN)/tables
	$(PYTHON) experiments/forest_fixing.py --out $(RERUN)/forest_fixing.csv
	$(PYTHON) experiments/literature_fixing.py --instances $(INSTANCES) --out $(RERUN)/literature_fixing.csv
	$(PYTHON) experiments/rc_timing.py --instances $(INSTANCES) --out $(RERUN)/rc_timing.csv
	$(PYTHON) experiments/bb_fixing.py --instances $(INSTANCES) --variants base,best --worker-cap-gb 8 \
	    --mem-limit-gb 4 --out $(RERUN)/bb_fixing.csv
	$(PYTHON) experiments/forest_fixing_table.py $(RERUN)/forest_fixing.csv \
	    --rows $(RERUN)/tables/forest_fixing.tex --macros $(RERUN)/tables/forest_fixing_macros.tex > /dev/null
	$(PYTHON) experiments/literature_fixing_table.py $(RERUN)/literature_fixing.csv \
	    --rc-timing $(RERUN)/rc_timing.csv \
	    --rows $(RERUN)/tables/literature_fixing.tex --macros $(RERUN)/tables/literature_fixing_macros.tex > /dev/null
	$(PYTHON) experiments/bb_table.py $(RERUN)/rc_timing.csv $(RERUN)/bb_fixing.csv \
	    --rows $(RERUN)/tables/bb_fixing.tex --macros $(RERUN)/tables/bb_fixing_macros.tex > /dev/null

experiments-screening:      ## MineLib screening, with and without HiGHS (no Gurobi; a few hours)
	mkdir -p $(RERUN)/minelib_screening $(RERUN)/minelib_screening_highs
	for i in $(MINELIB_NAMES); do \
	  $(PYTHON) experiments/minelib_screening.py $(MINELIB)/$$i --grid-only \
	      --cases experiments/campaign/stored_bounds.tsv > $(RERUN)/minelib_screening/$$i.jsonl || exit 1; \
	  $(PYTHON) experiments/minelib_screening.py $(MINELIB)/$$i --grid-only --highs \
	      --cases experiments/campaign/stored_bounds.tsv > $(RERUN)/minelib_screening_highs/$$i.jsonl || exit 1; \
	done

experiments-campaign:       ## MineLib fixing campaign, 750 runs (Gurobi; about 12 h with JOBS=6)
	mkdir -p $(RERUN)/tables
	CAMPAIGN_RESULTS=$(abspath $(RERUN))/campaign MINELIB=$(MINELIB) PYTHON=$(PYTHON) JOBS=$(JOBS) \
	    bash experiments/campaign/run_campaign.sh all
	$(PYTHON) experiments/campaign/tables.py --runs $(RERUN)/campaign/runs.jsonl \
	    --strong $(RERUN)/campaign/strong_lb.tsv --out $(RERUN)/tables --prefix campaign_ \
	    $(if $(wildcard $(RERUN)/minelib_screening/*.jsonl),--screening $(RERUN)/minelib_screening)

experiments-v1.1.0:         ## first MineLib campaign (release v1.1.0, superseded; about two days)
	mkdir -p $(RERUN)
	OUT=$(RERUN)/minelib_fixing.jsonl bash experiments/minelib_fixing.sh

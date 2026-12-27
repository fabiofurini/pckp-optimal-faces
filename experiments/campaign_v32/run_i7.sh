#!/bin/bash
# v3.2 rerun on the i7-12700, night of 26 Dec 2026.  Order: campaign seeds 1-2 (1200 s),
# then the short experiments that measure times, alone (screening, static counts, PCKP benchmark),
# then campaign seed 3.  Everything detached from the ssh session.
cd "$(dirname "$0")"
V=$PWD; ROOT=$(cd ../.. && pwd)
mkdir -p out_i7 nodefiles screening_i7
export NODEFILE_DIR=$V/nodefiles
L=$V/run_i7.log
echo "$(date +%T) run_i7 start $(git -C $ROOT rev-parse --short HEAD)" >> $L
python3 sched_i7.py campaign_i7.jsonl campaign_i7.log 1,2
echo "$(date +%T) seeds 1-2 done" >> $L
echo "$(date +%T) screening start" >> screening_i7/log.txt
for i in sm2 kd p4hd marvin mclaughlin_limit zuck_medium w23 zuck_large; do
  taskset -c 0 python3 ../minelib_screening.py $ROOT/instances_raw/minelib/$i --grid-only > screening_i7/$i.jsonl 2> screening_i7/$i.err
  echo "$(date +%T) done $i rc=$?" >> screening_i7/log.txt
done
echo "$(date +%T) all done" >> screening_i7/log.txt
echo "$(date +%T) static start" >> $L
taskset -c 0 python3 static_fixing.py > all_i7.jsonl 2> static_i7.err
echo "$(date +%T) static end rc=$?" >> $L
mkdir -p benchmark_i7
echo "$(date +%T) benchmark start" >> benchmark_i7/log.txt
(cd $ROOT && taskset -c 0 make experiments-benchmark PYTHON=python3 RERUN=experiments/campaign_v32/benchmark_i7 > experiments/campaign_v32/benchmark_i7/make.out 2>&1)
echo "$(date +%T) benchmark end rc=$?" >> benchmark_i7/log.txt
python3 sched_i7.py campaign_i7.jsonl campaign_i7.log 3
echo "$(date +%T) run_i7 all done" >> $L

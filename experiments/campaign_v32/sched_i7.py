"""Rerun of the v3.2 campaign on the i7-12700 (32 GB), night of 26 Dec 2026.
Same queue as sched3.py (i5), restricted to the seeds given as third argument (e.g. 1,2 then 3).
Each run is pinned to one of the eight performance cores (CPUs 0,2,...,14; their hyperthread
siblings and the efficiency cores stay idle).
Protocol: 1200 s end-to-end, Gurobi MemLimit 4 GB, 1 thread, no start, no cutoff.
Memory guard: a run starts only if MemAvailable >= 3.5 GB; at most two mclaughlin_limit runs at a time,
launched first when a slot is free, with at most seven runs in all next to them;
if MemAvailable < 0.8 GB the newest run other than mclaughlin_limit is killed and requeued (recorded as killed_low_mem at
the third kill).  The runs execute in a directory on disk, so that Gurobi node files
(NodefileStart 0.5 GB) never go to the tmpfs /tmp.  No launch after the deadline."""
import subprocess, time, os, sys, json, glob, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
OUT, LOG = sys.argv[1], sys.argv[2]
CORES = [0, 2, 4, 6, 8, 10, 12, 14]
START_GB, KILL_GB, TL, MEM = 3.5, 0.8, "1200", "4"
WORK = os.environ.get("NODEFILE_DIR", os.path.join(HERE, "nodefiles"))   # on disk: Gurobi node files must not go to tmpfs
DEADLINE = datetime.datetime.fromisoformat(os.environ.get("SCHED_DEADLINE", "2026-12-27T11:30"))
QUEUE = os.environ.get("SCHED_QUEUE", "queue3.txt")      # queue_s.txt: KNOWN-S and BESTK-S (27 Dec 2026)
def avail_gb():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable:"):
            return int(l.split()[1]) / 2**20
def log(msg):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")
def tag(j): return "_".join(j)
SEEDS = set(sys.argv[3].split(","))
queue = [j for j in (l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, QUEUE)) if l.strip()) if j[3] in SEEDS]
def recorded():
    s = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            r = json.loads(l); s.add("_".join((r["instance"], r["cap"], r["config"], str(r["seed"]))))
    return s
running = {}       # core -> (proc, job, t0, fo_path)
killed = {}       # tag -> number of kills
log(f"sched_i7 start: queue {QUEUE}, seeds {sys.argv[3]}, {len(queue)} jobs, TL {TL}s, mem {MEM} GB, deadline {DEADLINE}, avail {avail_gb():.1f} GB")
while True:
    for core, (p, job, t0, fpath) in list(running.items()):
        if p.poll() is not None:
            txt = open(fpath).read().strip()
            if p.returncode == 0 and txt:
                with open(OUT, "a") as g:
                    g.write(txt.splitlines()[-1] + "\n")
                log(f"done {tag(job)} core {core} {time.time()-t0:.0f}s")
            elif p.returncode == -9:
                pass
            else:
                log(f"FAILED {tag(job)} rc={p.returncode}: {open(fpath[:-4] + '.err').read()[-400:]}")
            del running[core]
    a = avail_gb()
    rec = recorded()
    run_tags = {tag(v[1]) for v in running.values()}
    if running and a < KILL_GB:
        # the newest run that is not mclaughlin_limit (the bottleneck), if there is one
        other = [k for k in running if running[k][1][0] != "mclaughlin_limit"] or list(running)
        core = max(other, key=lambda k: running[k][2])
        p, job, t0, fpath = running.pop(core)
        p.kill(); p.wait()
        killed[tag(job)] = killed.get(tag(job), 0) + 1
        if killed[tag(job)] >= 3:
            with open(OUT, "a") as g:
                g.write(json.dumps(dict(instance=job[0], cap=job[1], config=job[2], seed=int(job[3]),
                                        status="killed_low_mem")) + "\n")
            log(f"KILLED three times {tag(job)}: recorded as killed_low_mem")
        else:
            os.remove(fpath)
            log(f"KILLED {tag(job)} (avail {a:.2f} GB), requeued")
        time.sleep(10); continue
    now = datetime.datetime.now()
    pending = [j for j in queue if tag(j) not in rec and tag(j) not in run_tags]
    if not running and (not pending or now >= DEADLINE):
        log("all done" if not pending else f"deadline reached, {len(pending)} jobs not run"); break
    free = [c for c in CORES if c not in running]
    if free and pending and a >= START_GB and now < DEADLINE:
        mcl = [v[1] for v in running.values() if v[1][0] == "mclaughlin_limit"]
        def ok(j):
            if j[0] != "mclaughlin_limit": return True
            return len(mcl) < 2           # two mclaughlin_limit runs at a time
        cand = [j for j in pending if ok(j)]
        cand.sort(key=lambda j: j[0] != "mclaughlin_limit")   # mclaughlin_limit first (stable)
        if (mcl or (cand and cand[0][0] == "mclaughlin_limit")) and len(running) >= len(CORES) - 1:
            cand = []                                          # seven runs at most with mclaughlin_limit
        if cand:
            job, core = cand[0], free[0]
            fpath = os.path.join(HERE, "out_i7", tag(job) + ".out")
            fo, fe = open(fpath, "w"), open(fpath[:-4] + ".err", "w")
            p = subprocess.Popen(["taskset", "-c", str(core), sys.executable, os.path.join(HERE, "pilot.py")] + job,
                                 stdout=fo, stderr=fe, text=True, cwd=WORK, start_new_session=True,
                                 env=dict(os.environ, CAMPAIGN_TIME_LIMIT=TL, PILOT_MEM_GB=MEM))
            fo.close(); fe.close()
            running[core] = (p, job, time.time(), fpath)
            log(f"launch {tag(job)} core {core} (avail {a:.1f} GB, running {len(running)})")
            time.sleep(6); continue
    time.sleep(3)

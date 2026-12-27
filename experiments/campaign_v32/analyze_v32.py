"""Tables and numbers of the v3.2 experiments.

  python3 analyze_v32.py [--partial]   the paper: the i7-12700 campaign of 26-27 Dec 2026
                                       (campaign_i7.jsonl, screening_i7/, all_i7.jsonl; 1200 s, seeds 1-3;
                                       KNOWN-S and BESTK-S from campaign_i7_s.jsonl, 27 Dec 2026),
                                       written to tables/
  python3 analyze_v32.py --i5          the earlier i5-14500T campaign of 22 Dec 2026, kept for reference
                                       (campaign_v32.jsonl, screening_i5/, all.jsonl; 600 s, seeds 1-2),
                                       written to tables_i5/
  writes numbers_v32_data.tex, tab_minelib_v32.tex, tab_cases_v32.tex, cases_v32.json, and prints a summary

Rules (fixed before looking at the results, as in the v3.1 campaign); TL is the budget (1200 s, or 600 s
for the i5 campaign):
  * a run is solved when Gurobi proves optimality within the budget (TL end to end);
    time_limit, mem_limit and killed_low_mem runs are unsolved and count as TL;
  * a configuration that fixes nothing ("derived") has the model of BASE: its outcome is the BASE run
    of the same seed, delayed by its own preprocessing (solved only if the sum stays within TL);
  * per case and configuration, the median over the seeds of the end-to-end time (with two seeds, their mean); the shifted geometric
    mean (shift 10 s) over the cases; speedup = SGM(BASE) / SGM(method);
  * main tables: the 40 cases of the 8 instances with more than 10 000 blocks (as in v3.1); the text also
    gives the factor on all 50 cases.
"""
import json, math, os, sys, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
I5 = "--i5" in sys.argv
PAPER = os.environ.get("V32_TABLES", os.path.join(HERE, "tables_i5" if I5 else "tables"))   # the paper inputs tables/
if I5:
    # i5: seeds 1 and 2 (decided on 22 Dec 2026 at 01:40, before any seed-2 result, because the night
    # was too short for the third seed)
    TL, SEEDS, RUNS, SCREENING, STATIC = 600.0, (1, 2), "campaign_v32.jsonl", "screening_i5", "all.jsonl"
else:
    # i7: seeds 1 and 2 first, then seed 3, which the paper uses because it finished (decided on 26 Dec 2026,
    # before the campaign started)
    TL, SEEDS, RUNS, SCREENING, STATIC = 1200.0, (1, 2, 3), "campaign_i7.jsonl", "screening_i7", "all_i7.jsonl"
# --seed1 for the first seed only, --seeds 1,2 for a subset
if "--seed1" in sys.argv:
    SEEDS = (1,)
if "--seeds" in sys.argv:
    SEEDS = tuple(int(x) for x in sys.argv[sys.argv.index("--seeds") + 1].split(","))
CONFIGS = ["BASE", "UP", "KNOWN-H", "RC-H", "BEST-H", "BESTK-H", "RC-S", "BEST-S"]
if not I5:
    # KNOWN-S and BESTK-S: added on 27 Dec 2026, after the campaign, same machine and protocol (queue_s.txt)
    CONFIGS += ["KNOWN-S", "BESTK-S"]
ORDER = ["mclaughlin_limit", "sm2", "w23", "marvin", "p4hd", "kd", "zuck_large", "zuck_medium",
         "zuck_small", "newman1"]
CAPS = ["f0.05", "f0.1", "f0.25", "f0.5", "f0.75"]
PARTIAL = "--partial" in sys.argv

runs = {}
for f in [RUNS] + ([] if I5 else ["campaign_i7_s.jsonl"]):
    for l in open(os.path.join(HERE, f)):
        r = json.loads(l)
        runs[(r["instance"], r["cap"], r["config"], r["seed"])] = r
size = {}
for l in open(os.path.join(HERE, "..", "campaign", "cases.tsv")):
    if l.strip() and not l.startswith("#"):
        f_ = l.rstrip("\n").split("\t")
        size[f_[0]] = (int(f_[4]), int(f_[5]))


def outcome(i, c, g, s):
    """(solved, end-to-end time capped at TL) or None if the run (or its BASE) is missing."""
    r = runs.get((i, c, g, s))
    if r is None:
        return None
    if r.get("status") == "derived":
        b = runs.get((i, c, "BASE", s))
        if b is None:
            return None
        sb, tb = outcome(i, c, "BASE", s)
        t = tb + r["prep_s"]
        return (sb and t <= TL, min(t, TL))
    if r.get("status") == "optimal":
        return (r["total_s"] <= TL + 1.0, min(r["total_s"], TL))
    return (False, TL)


def sgm(ts, shift=10.0):
    return math.exp(sum(math.log(t + shift) for t in ts) / len(ts)) - shift


cases_all = [(i, c) for i in ORDER for c in CAPS]
cases_big = [(i, c) for (i, c) in cases_all if size.get(i, (0,))[0] > 10000 and i not in ("zuck_small", "newman1")]


def complete(case, g):
    return all(outcome(case[0], case[1], g, s) is not None for s in SEEDS)


def median_time(case, g):
    ts = [outcome(case[0], case[1], g, s) for s in SEEDS]
    ts = [t for t in ts if t is not None]
    return st.median([t[1] for t in ts]) if ts else None


def fixed(case, g):
    for s in SEEDS:
        r = runs.get((case[0], case[1], g, s))
        if r is not None:
            return r.get("fixed_pct", 0.0)
    return None


def summary(cases, configs=CONFIGS):
    # only cases complete for every configuration compared (all of them at the end of the campaign)
    cl = [k for k in cases if all(complete(k, g) for g in configs)]
    out = {}
    for g in configs:
        oc = [outcome(k[0], k[1], g, s) for k in cl for s in SEEDS]
        out[g] = dict(solved=sum(o[0] for o in oc), runs=len(oc),
                      sgm=sgm([median_time(k, g) for k in cl]) if cl else float("nan"),
                      fixed=st.mean(fixed(k, g) for k in cl) if cl else float("nan"),
                      prep=st.mean(runs[(k[0], k[1], g, s)].get("prep_s", 0.0) for k in cl for s in SEEDS) if cl else 0)
    for g in configs:
        out[g]["speedup"] = out["BASE"]["sgm"] / out[g]["sgm"] if cl else float("nan")
    return cl, out


def pair(cases, a, b):
    """runs solved by a and not by b, and conversely (same case and seed)."""
    x = y = 0
    for k in cases:
        for s in SEEDS:
            oa, ob = outcome(k[0], k[1], a, s), outcome(k[0], k[1], b, s)
            if oa and ob:
                x += oa[0] and not ob[0]
                y += ob[0] and not oa[0]
    return x, y


def fmt(x, d=1):
    return f"{x:.{d}f}"


cl, sm = summary(cases_big)
print(f"cases complete: {len(cl)} of {len(cases_big)} (big), runs recorded {len(runs)}")
for g in CONFIGS:
    v = sm[g]
    print(f"{g:8s} fixed {v['fixed']:5.1f}  prep {v['prep']:5.1f}  solved {v['solved']:3d}/{v['runs']}  "
          f"SGM {v['sgm']:6.1f}  speedup {v['speedup']:.2f}")
clA, smA = summary(cases_all)
hard = [k for k in cl if any(outcome(k[0], k[1], "BASE", s)[1] > 10 for s in SEEDS)]
clH, smH = summary(hard)
print(f"all 50: complete {len(clA)}, BESTK/KNOWN {smA['KNOWN-H']['sgm']/smA['BESTK-H']['sgm']:.2f}, "
      f"BESTK/BASE {smA['BESTK-H']['speedup']:.2f}")
print(f"hard ({len(clH)}): BESTK/KNOWN {smH['KNOWN-H']['sgm']/smH['BESTK-H']['sgm']:.2f}, "
      f"BESTK speedup {smH['BESTK-H']['speedup']:.2f}")
wk, kw = pair(cl, "BESTK-H", "KNOWN-H")
wb, bw = pair(cl, "BESTK-H", "BASE")
print(f"BESTK-H vs KNOWN-H: {wk} runs only BESTK, {kw} only KNOWN; vs BASE: {wb} / {bw}")

# ------------------------------------------------------------------ numbers for the text
mac = {}
for g, k in (("BASE", "Base"), ("UP", "Up"), ("KNOWN-H", "KnownH"), ("RC-H", "RcH"), ("BEST-H", "BestH"),
             ("BESTK-H", "BestKH"), ("RC-S", "RcS"), ("BEST-S", "BestS"), ("KNOWN-S", "KnownS"), ("BESTK-S", "BestKS")):
    if g not in sm:
        continue
    v = sm[g]
    mac[f"Fix{k}"] = fmt(v["fixed"])
    mac[f"Prep{k}"] = fmt(v["prep"])
    mac[f"Solved{k}"] = str(v["solved"])
    mac[f"Sgm{k}"] = fmt(v["sgm"])
    mac[f"Speedup{k}"] = fmt(v["speedup"], 2)
mac["Runs"] = str(sm["BASE"]["runs"])
mac["Cases"] = str(len(cl))
mac["RatioBestKKnown"] = fmt(sm["KNOWN-H"]["sgm"] / sm["BESTK-H"]["sgm"], 2)
mac["RatioBestKKnownAll"] = fmt(smA["KNOWN-H"]["sgm"] / smA["BESTK-H"]["sgm"], 2)
mac["SpeedupBestKHAll"] = fmt(smA["BESTK-H"]["speedup"], 2)
mac["CasesAll"] = str(len(clA))
mac["RatioBestKKnownHard"] = fmt(smH["KNOWN-H"]["sgm"] / smH["BESTK-H"]["sgm"], 2)
mac["CasesHard"] = str(len(clH))
mac["OnlyBestK"], mac["OnlyKnown"] = str(wk), str(kw)
mac["OnlyBestKBase"], mac["OnlyBaseBestK"] = str(wb), str(bw)
mac["RcHNone"] = str(sum(fixed(k, "RC-H") == 0 for k in cl))
mac["KnownNone"] = str(sum(fixed(k, "KNOWN-H") == 0 for k in cl))
mac["BestKBeyondKnown"] = str(sum(fixed(k, "BESTK-H") > fixed(k, "KNOWN-H") + 1e-9 for k in cl))
mac["BestKFiveMore"] = str(sum(fixed(k, "BESTK-H") >= fixed(k, "KNOWN-H") + 5 for k in cl))
# exceptions named in Section 6.3 (cases of Table A.1)
def nsolved(k, g):
    return sum(outcome(k[0], k[1], g, s)[0] for s in SEEDS)
exc_unsolved = [k for k in cl if all(nsolved(k, g) == 0 for g in ("BASE", "KNOWN-H", "BESTK-H"))]
exc_base = [k for k in cl if k not in exc_unsolved and
            median_time(k, "BASE") < min(median_time(k, "KNOWN-H"), median_time(k, "BESTK-H"))]
exc_known = [k for k in cl if k not in exc_unsolved and
             median_time(k, "KNOWN-H") < median_time(k, "BESTK-H") / 1.1 and
             median_time(k, "BESTK-H") - median_time(k, "KNOWN-H") > 1.0]
mac["ExcUnsolved"] = str(len(exc_unsolved))
mac["ExcBase"] = str(len(exc_base))
mac["ExcKnown"] = str(len(exc_known))
print("exceptions unsolved", exc_unsolved)
print("exceptions BASE fastest", exc_base)
print("exceptions KNOWN-H >10% and >1 s faster than BESTK-H", exc_known)


# ------------------------------------------------------------------ preprocessing work (SCREENING, minelib_screening.py --grid-only)
# the 40 cases of the 8 large instances, heuristic lower bound; maximum flows and seconds of the fixing phase
scr = []
for inst in ("mclaughlin_limit", "sm2", "w23", "marvin", "p4hd", "kd", "zuck_large", "zuck_medium"):
    for l in open(os.path.join(HERE, SCREENING, inst + ".jsonl")):
        r = json.loads(l)
        if r.get("status") == "ok" and r.get("grid") and r["lb_kind"] == "H" and r["cap"] != "own":
            assert r["methods_agree"] and r["rc_subset_full"]
            scr.append(r)
assert len(scr) == 40, len(scr)
sf = lambda m, f: sum(r[m][f] for r in scr)
mac["ScrRunsFull"] = str(round(sf("full", "runs") / 1000))
mac["ScrRunsSel"] = str(round(sf("selective", "runs") / 1000))
mac["ScrRunsFewer"] = str(round(100 * (1 - sf("selective", "runs") / sf("full", "runs"))))
mac["ScrEarlyThr"] = str(round(sf("threshold", "early") / 1000))
mac["ScrSecFull"] = str(round(sf("full", "seconds")))
mac["ScrSecSel"] = str(round(sf("selective", "seconds")))
mac["ScrSecThr"] = str(round(sf("threshold", "seconds")))
mac["ScrFactor"] = fmt(sf("full", "seconds") / sf("threshold", "seconds"))

# ------------------------------------------------------------------ static counts (static_fixing.py -> STATIC)
S = {(r["instance"], r["cap"], r["lb"]): r for r in map(json.loads, open(os.path.join(HERE, STATIC)))}
for lb in ("H", "S"):
    rs = [S[(i, c, lb)] for (i, c) in cases_big]
    for key, name in (("UP", "Up"), ("CW", "Cw"), ("RC", "Rc"), ("BP", "Bp"), ("BEST", "Best"), ("UP+CW", "UpCw"),
                      ("UP+CW+BP", "Known"), ("BEST+UP+CW", "BestK"), ("BEST_not_in_UP+CW+BP", "BestBeyond")):
        mac[f"Stat{name}{lb}"] = fmt(st.mean(r[key] for r in rs))
    mac[f"StatBpNotBest{lb}"] = str(sum(r["BP_not_in_BEST"] > 0 for r in rs))
    mac[f"StatBestKMore{lb}"] = str(sum(r["BEST+UP+CW"] > r["UP+CW+BP"] + 1e-9 for r in rs))
    mac[f"StatBestKLess{lb}"] = str(sum(r["BEST+UP+CW"] < r["UP+CW+BP"] - 1e-9 for r in rs))
    mac[f"StatBestKFive{lb}"] = str(sum(r["BEST+UP+CW"] >= r["UP+CW+BP"] + 5 for r in rs))
    mac[f"StatBestMoreKnown{lb}"] = str(sum(r["BEST"] > r["UP+CW+BP"] + 1e-9 for r in rs))
print({k: v for k, v in mac.items() if k.startswith("Stat")})

if True:
    lines = ["% generated by experiments/campaign_v32/analyze_v32.py" + (" --i5" if I5 else "") + " -- do not edit" + (" (PARTIAL DATA)" if PARTIAL else "")]
    for k, v in mac.items():
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    open(os.path.join(PAPER, "numbers_v32_data.tex"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ Table 2
rows = [("BASE", None), ("UP", None), ("KNOWN-H", None), ("RC-H", None), ("BEST-H", None), ("BESTK-H", None),
        ("mid", "Strong LB (idealized scenario)"), ("KNOWN-S", None), ("RC-S", None), ("BEST-S", None),
        ("BESTK-S", None)]
rows = [(g, t) for g, t in rows if g == "mid" or g in CONFIGS]
groups = [["BASE", "UP", "KNOWN-H", "RC-H", "BEST-H", "BESTK-H"], [g for g in ("KNOWN-S", "RC-S", "BEST-S", "BESTK-S") if g in CONFIGS]]
best = {}
for grp in groups:
    for col, f in (("solved", max), ("sgm", min), ("speedup", max)):
        bv = f(sm[g][col] for g in grp)
        for g in grp:
            best[(g, col)] = sm[g][col] == bv
T = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule",
     "Method & Fixed (\\%) & Preprocessing (s) & Solved & SGM (s) & Speedup\\\\", "\\midrule"]
for g, title in rows:
    if g == "mid":
        T += ["\\midrule", f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{title}}}}}\\\\"]
        continue
    v = sm[g]
    b = lambda col, s: f"\\textbf{{{s}}}" if best[(g, col)] else s
    fx = "--" if g == "BASE" else fmt(v["fixed"])
    pp = "--" if g == "BASE" else fmt(v["prep"])
    T.append(f"\\meth{{{g}}} & {fx} & {pp} & {b('solved', str(v['solved']))} & {b('sgm', fmt(v['sgm']))} & "
             f"{b('speedup', fmt(v['speedup'], 2))}\\\\")
T += ["\\bottomrule", "\\end{tabular}"]
if True:
    open(os.path.join(PAPER, "tab_minelib_v32.tex"), "w").write("\n".join(T) + "\n")

# ------------------------------------------------------------------ Table A.1, case by case (all 50 cases)
CAP = {"f0.05": "0.05", "f0.1": "0.10", "f0.25": "0.25", "f0.5": "0.50", "f0.75": "0.75"}
A = ["\\begin{tabular}{@{}lrrrrrrrrr@{}}", "\\toprule",
     "& & & & \\multicolumn{3}{c}{Fixed (\\%)} & \\multicolumn{3}{c}{End-to-end time (s)}\\\\",
     "\\cmidrule(lr){5-7}\\cmidrule(l){8-10}",
     "Instance & $\\rho$ & $n$ & $m$ & \\meth{UP} & \\meth{KNOWN} & \\meth{BESTK} & \\meth{BASE} & "
     "\\meth{KNOWN-H} & \\meth{BESTK-H}\\\\", "\\midrule"]


def thou(x):
    return f"{x:,}".replace(",", "\\,")


def tcell(k, g):
    """(cell, rank): rank = (fewer seeds solved is worse, then longer time), None if nothing is solved."""
    oc = [outcome(k[0], k[1], g, s) for s in SEEDS]
    if any(o is None for o in oc):
        return "n/a", None
    ns = sum(o[0] for o in oc)
    if ns == 0:
        return "--", None
    if ns == len(SEEDS):
        m = st.median(o[1] for o in oc)
        return fmt(m), (-ns, round(m, 1))
    solved = sorted(o[1] for o in oc if o[0])
    m = solved[-1]
    return fmt(m) + ("\\rlap{$^{**}$}" if ns == 2 else "\\rlap{$^{*}$}"), (-ns, round(m, 1))


for idx, inst in enumerate(ORDER):
    if idx:
        A.append("\\addlinespace[2pt]")
    for j, cap in enumerate(CAPS):
        k = (inst, cap)
        n, m = size.get(inst, (0, 0))
        head = (f"\\meth{{{inst.replace('_', chr(92) + '_')}}} & {CAP[cap]} & {thou(n)} & {thou(m)}" if j == 0
                else f"  & {CAP[cap]} &  & ")
        fx = []
        for g in ("UP", "KNOWN-H", "BESTK-H"):
            v = fixed(k, g)
            fx.append("n/a" if v is None else fmt(v))
        cells = [tcell(k, g) for g in ("BASE", "KNOWN-H", "BESTK-H")]
        # bold: the configuration that solves the case with the most seeds and, among these, in the least time
        vals = [c[1] for c in cells if c[1] is not None]
        bestv = min(vals) if vals else None
        tc = [("\\textbf{" + c[0] + "}") if (bestv is not None and c[1] == bestv) else c[0] for c in cells]
        A.append(head + " & " + " & ".join(fx) + " & " + " & ".join(tc) + "\\\\")
A += ["\\bottomrule", "\\end{tabular}"]
if True:
    open(os.path.join(PAPER, "tab_cases_v32.tex"), "w").write("\n".join(A) + "\n")
print("\n".join(T))

# ------------------------------------------------------------------ per-case data of the website (tools/build_site_data.py)
SITE = {}
for k in cases_all:
    e = {"fixed": {}, "time": {}, "solved": {}}
    for g in CONFIGS:
        oc = [outcome(k[0], k[1], g, s) for s in SEEDS]
        v = fixed(k, g)
        e["fixed"][g] = None if v is None else round(v, 1)
        if any(o is None for o in oc):
            e["time"][g], e["solved"][g] = None, None
            continue
        ns = sum(o[0] for o in oc)
        e["solved"][g] = ns
        e["time"][g] = round(st.median(o[1] for o in oc), 1) if ns == len(SEEDS) else None
        if 0 < ns < len(SEEDS):        # as Table A.1: the largest time of the solved seeds, marked
            e.setdefault("partial", {})[g] = round(max(o[1] for o in oc if o[0]), 1)
    e["easy"] = all(outcome(k[0], k[1], "BASE", s)[0] and outcome(k[0], k[1], "BASE", s)[1] <= 10 for s in SEEDS)
    SITE[f"{k[0]} {k[1]}"] = e
with open(os.path.join(PAPER, "cases_v32.json"), "w") as f:
    json.dump({"seeds": list(SEEDS), "time_limit": TL, "configs": CONFIGS, "cases": SITE}, f, indent=1, sort_keys=True)
    f.write("\n")

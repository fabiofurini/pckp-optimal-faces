"""Summary of experiments/results/minelib_fixing.jsonl: per case, runs solved,
median total time (reduced costs included; a time-limit run counts with its
recorded time, at least the time limit),
median exit gap, share of fixed variables; consistency checks (all runs of a
case reach the same optimum, no incumbent above it); shifted geometric means.

    python experiments/minelib_fixing_summary.py experiments/results/minelib_fixing.jsonl
"""
import json
import statistics as st
import sys
from collections import defaultdict

fn = sys.argv[1] if len(sys.argv) > 1 else "experiments/results/minelib_fixing.jsonl"
TL = float(sys.argv[2]) if len(sys.argv) > 2 else 1800.0
rows, fails = [], []
for line in open(fn):
    if not line.strip():
        continue
    r = json.loads(line)
    (rows if "variant" in r else fails).append(r)

case = defaultdict(lambda: defaultdict(list))
for r in rows:
    case[(r["name"], r["cap_label"])][r["variant"]].append(r)

solved = lambda r: r["status"] in ("optimal", "cutoff")
VARS = ("base", "fix_heur", "fix_adv")


def capkey(c):
    return -1.0 if c == "own" else float(c[1:])


# consistency: all solved runs of a case agree; no incumbent above a proven optimum
bad = 0
for k, v in case.items():
    allr = [r for vs in v.values() for r in vs]
    opt = sorted({r["incumbent"] for r in allr if solved(r) and r["incumbent"] is not None})
    if opt and opt[-1] - opt[0] > 1e-6 * max(1, abs(opt[-1])):
        bad += 1
        print("INCONSISTENT optimum", k, opt)
    if opt:
        z = max(opt)
        for r in allr:
            if r["incumbent"] is not None and r["incumbent"] > z + 1e-6 * max(1, abs(z)):
                bad += 1
                print("INCUMBENT ABOVE OPTIMUM", k, r["variant"], r["seed"])


def cell(rs):
    if not rs:
        return "-", None, None
    ns = sum(solved(r) for r in rs)
    t = st.median(r["total_s"] if solved(r) else max(TL, r["total_s"]) for r in rs)
    gaps = [r["final_gap"] for r in rs if r["final_gap"] is not None]
    g = st.median(gaps) if gaps else None
    return f"{ns}/{len(rs)}", t, g


def fmt_g(g):
    return "   -    " if g is None else ("   0    " if g == 0 else f"{100 * g:8.4f}%")


hdr = f"{'case':20s} {'fix heur':>8s} {'fix adv':>8s} | " + " | ".join(f"{v:>8s} {'solved':>6s} {'t_med':>7s} {'gap_med':>9s}" for v in VARS)
print("\n" + hdr)
for k in sorted(case, key=lambda k: (k[0], capkey(k[1]))):
    v = case[k]
    n = next(iter(v.values()))[0]["n"]
    fs = lambda var: (st.median([(r["fixed0"] + r["fixed1"]) / n for r in v[var]]) if v.get(var) else None)
    pf = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    cells = []
    for var in VARS:
        s_, t, g = cell(v.get(var, []))
        cells.append(f"{'':>8s} {s_:>6s} {('-' if t is None else f'{t:7.1f}'):>7s} {fmt_g(g):>9s}")
    print(f"{k[0][:12] + ' ' + k[1]:20s} {pf(fs('fix_heur')):>8s} {pf(fs('fix_adv')):>8s} | " + " | ".join(cells))

# shifted geometric mean (shift 10 s) over the cases with every variant
import math
sgm = lambda xs: math.exp(sum(math.log(x + 10) for x in xs) / len(xs)) - 10
full = [v for v in case.values() if all(v.get(var) for var in VARS)]
if full:
    print(f"\nover the {len(full)} cases with all variants (a time-limit run counts with its recorded time, at least {TL:.0f} s):")
    for var in VARS:
        ts = [cell(v[var])[1] for v in full]
        ns = sum(solved(r) for v in full for r in v[var]); nt = sum(len(v[var]) for v in full)
        gs = [r["final_gap"] for v in full for r in v[var] if r["final_gap"] is not None and not solved(r)]
        print(f"  {var:9s} solved {ns}/{nt} runs, shifted geo-mean of median time {sgm(ts):7.1f} s"
              + (f", median exit gap of unsolved runs {100 * st.median(gs):.4f}%" if gs else ""))
print(f"\nconsistency problems: {bad};  failed processes: {len(fails)}")
for f in fails:
    print("  FAIL", f.get("name"), f.get("cap_label"), f.get("seed"), f.get("variant_req"), f.get("status"))

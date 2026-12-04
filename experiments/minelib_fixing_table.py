"""LaTeX rows and macros of the MineLib fixing experiment (paper, Section
"Hard open-pit instances"), from experiments/results/minelib_fixing.jsonl.

Per case (instance, capacity): share of the items fixed with the heuristic LB
and with the strong LB; for each variant the median total time over the seeds
(reduced costs included), or, when the median run is not solved, its exit gap
in parentheses, or "mem." when the runs fail for lack of memory; a superscript
gives the number of seeds solved when only some are.  Two summary rows over
the cases where every variant runs.

    python experiments/minelib_fixing_table.py experiments/results/minelib_fixing.jsonl \\
        --rows experiments/results/tables/minelib_fixing.tex \\
        --macros experiments/results/tables/minelib_fixing_macros.tex
"""
from __future__ import annotations

import argparse
import json
import math
import statistics as st
from collections import defaultdict

VARS = ("base", "fix_heur", "fix_adv")
TL = 1800.0
SHORT = {"mclaughlin_limit": "mclaughlin", "zuck_large": "zuck\\_large", "zuck_medium": "zuck\\_medium"}


def capkey(c):
    return -1.0 if c == "own" else float(c[1:])


def gen(x):
    return f"\\gen{{{x}}}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--rows", required=True)
    ap.add_argument("--macros", required=True)
    a = ap.parse_args()

    case = defaultdict(lambda: defaultdict(list))
    fails = defaultdict(lambda: defaultdict(int))
    for line in open(a.results):
        if not line.strip():
            continue
        r = json.loads(line)
        if "variant" in r:
            case[(r["name"], r["cap_label"])][r["variant"]].append(r)
        else:                                   # the process died: Gurobi raised "Out of memory"
            fails[(r["name"], r["cap_label"])][r["variant_req"]] += 1
    keys = sorted(set(case) | set(fails), key=lambda k: (k[0], capkey(k[1])))
    solved = lambda r: r["status"] == "optimal"
    size = {}
    for k, v in case.items():
        r = next(iter(v.values()))[0]
        size[k[0]] = (r["n"], r["m"])

    def med_time(rs):
        return st.median(r["total_s"] if solved(r) else max(TL, r["total_s"]) for r in rs)

    def time_cell(rs):
        """median total time; the exit gap (%) in parentheses when the median run
        is not solved; a superscript with the seeds solved when only some are."""
        if not rs:
            return "mem."
        ns = sum(solved(r) for r in rs)
        srt = sorted(rs, key=lambda r: (r["total_s"] if solved(r) else math.inf))
        mid = srt[len(srt) // 2]
        if solved(mid):
            t = mid["total_s"]
            cell = gen(f"{t:.1f}" if t < 10 else f"{t:.0f}")
        else:
            g = 100 * mid["final_gap"]
            cell = "(" + gen(f"{g:.0f}" if g >= 1 else (f"{g:.3f}" if g >= 0.001 else "{<}0.001")) + ")"
        return cell + (f"$^{{{ns}}}$" if 0 < ns < len(rs) else "")

    rows, prev = [], None
    for k in keys:
        v = case.get(k, {})
        name, cap = k
        n = size.get(name, ("", ""))[0]
        first = name != prev
        prev = name
        cells = [SHORT.get(name, name) if first else "",
                 gen(f"{n:,}".replace(",", "\\,")) if first and n != "" else "",
                 "own" if cap == "own" else gen(cap[1:])]
        for var in ("fix_heur", "fix_adv"):
            rs = v.get(var, [])
            cells.append(gen(f"{100 * st.median(r['fixed_share'] for r in rs):.0f}") if rs else "--")
        cells += [time_cell(v.get(var, [])) for var in VARS]
        rows.append(" & ".join(cells) + "\\\\")

    # aggregates over the cases where every variant runs
    full = [k for k in keys if all(case.get(k, {}).get(var) for var in VARS)]
    sgm = lambda xs: math.exp(sum(math.log(x + 10) for x in xs) / len(xs)) - 10
    mac = {}
    mac["mlCases"] = len(keys)
    mac["mlInstances"] = len({k[0] for k in keys})
    mac["mlCompared"] = len(full)
    mac["mlRuns"] = 3 * len(full)
    for var, tag in zip(VARS, ("Base", "Heur", "Adv")):
        mac[f"mlSolved{tag}"] = sum(solved(r) for k in full for r in case[k][var])
        mac[f"mlSgm{tag}"] = f"{sgm([med_time(case[k][var]) for k in full]):.0f}"
    for var, tag in (("fix_heur", "Heur"), ("fix_adv", "Adv")):
        better = worse = 0
        for k in full:
            b, t = med_time(case[k]["base"]), med_time(case[k][var])
            better += t < 0.9 * b
            worse += t > 1.1 * b
        mac[f"mlBetter{tag}"] = better
        mac[f"mlWorse{tag}"] = worse
        mac[f"mlSame{tag}"] = len(full) - better - worse
        shares = [100 * st.median(r["fixed_share"] for r in case[k][var]) for k in keys if case.get(k, {}).get(var)]
        mac[f"mlFixed{tag}Min"] = f"{min(shares):.0f}"
        mac[f"mlFixed{tag}Max"] = f"{max(shares):.0f}"
        both = [k for k in full if all(solved(r) for r in case[k]["base"]) and all(solved(r) for r in case[k][var])]
        sp = [med_time(case[k]["base"]) / med_time(case[k][var]) for k in both]
        mac[f"mlSpeedMax{tag}"] = f"{max(sp):.0f}"
    rc = [st.median(r["rc_s"] for r in case[k]["fix_heur"]) for k in keys if case.get(k, {}).get("fix_heur")]
    mac["mlRcMin"] = f"{min(rc):.0f}"
    mac["mlRcMax"] = f"{max(rc):.0f}"
    # share of the total time of fix_adv spent on the reduced costs, over the solved runs
    share = [r["rc_s"] / r["total_s"] for k in keys for r in case.get(k, {}).get("fix_adv", []) if solved(r)]
    mac["mlRcShareMedian"] = f"{100 * st.median(share):.0f}"
    # cases that no variant solves: exit gaps
    nos = [k for k in full if not any(solved(r) for var in VARS for r in case[k][var])]
    mac["mlUnsolved"] = len(nos)
    mac["mlFailedRuns"] = sum(sum(d.values()) for d in fails.values())

    head = "% generated by experiments/minelib_fixing_table.py from experiments/results/minelib_fixing.jsonl -- do not edit\n"
    rows.append("\\midrule")
    rows.append(f"\\multicolumn{{5}}{{@{{}}l}}{{runs solved, {len(full)} cases}} & "
                + " & ".join(f"{gen(mac[f'mlSolved{t}'])}/{gen(mac['mlRuns'])}" for t in ("Base", "Heur", "Adv")) + "\\\\")
    rows.append("\\multicolumn{5}{@{}l}{shifted geometric mean of the times (s)} & "
                + " & ".join(gen(mac[f"mlSgm{t}"]) for t in ("Base", "Heur", "Adv")) + "\\\\")
    with open(a.rows, "w") as f:
        f.write(head + "\n".join(rows) + "\n")
    with open(a.macros, "w") as f:
        f.write(head + "".join(f"\\newcommand{{\\{k}}}{{\\gen{{{v}}}}}\n" for k, v in mac.items()))
    for k, v in mac.items():
        print(f"{k:22s} {v}")


if __name__ == "__main__":
    main()

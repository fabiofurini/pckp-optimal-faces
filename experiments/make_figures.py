"""Figures of the computational results, drawn from the raw results only.

Every figure is computed from the files in ``experiments/results/``; no number
is typed by hand.  Timeouts, memory failures and the cases where fixing does not
help are all drawn.

* ``benchmark_fixing.svg``  (``literature_fixing.csv``): per PCKP benchmark
  instance, the share of the items of Z fixed to 0 by the reduced costs of the
  dual optimum returned by HiGHS, by the canonical and by the strongest reduced
  costs, against the optimum, and by the strongest ones against the macroitem
  heuristic;
* ``rc_engine_speed.svg``  (``rc_timing.csv``): per benchmark instance, the time
  of the strongest reduced costs by one maximum closure per item (``cold``) and
  by the incremental C++ engine (``tree``);
* ``minelib_times.svg``  (``minelib_fixing.jsonl``): per hard MineLib case, the
  median total time over the seeds of each variant (reduced costs included);
* ``minelib_solved.svg``: runs solved, runs stopped by the time limit and runs
  that ran out of memory, per variant;
* ``minelib_gaps.svg``: the exit gap of every run that is not solved.

Usage::

    python experiments/make_figures.py                 # all figures -> experiments/results/figures/
    python experiments/make_figures.py --out DIR       # all figures -> DIR
    python experiments/make_figures.py --png DIR       # also PNG previews in DIR

Needs matplotlib.  The SVG files are deterministic: text is kept as text
(``svg.fonttype = none``), the element ids come from a fixed salt and no date is
written.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")

# ------------------------------------------------------------------ style
# Categorical slots in a fixed order (validated for colour-vision deficiencies);
# every series also has its own marker shape, so colour never carries identity alone.
SLOT = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
GOOD, WARNING, CRITICAL = "#0aac23", "#fbb315", "#dc3c3d"      # status: solved / time limit / memory

TIME_LIMIT = 1800.0          # seconds, as in minelib_fixing.py
VARIANTS = ("base", "fix_heur", "fix_adv")
VLABEL = {
    "base": "no fixing",
    "fix_heur": "fixing, heuristic LB",
    "fix_adv": "fixing, strong LB (optimum / best known — not an autonomous algorithm)",
}
VSHORT = {"base": "no fixing", "fix_heur": "fixing, heuristic LB", "fix_adv": "fixing, strong LB"}
VCOLOR = dict(zip(VARIANTS, SLOT))
VMARK = {"base": "o", "fix_heur": "s", "fix_adv": "D"}


def setup_style():
    plt.rcParams.update({
        "svg.fonttype": "none",
        "svg.hashsalt": "pckp-optimal-faces",
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica", "Liberation Sans"],
        "font.size": 9.5,
        "axes.labelsize": 10,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": INK,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.labelcolor": INK2,
        "ytick.labelcolor": INK,
        "xtick.major.size": 3,
        "ytick.major.size": 0,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })


def save(fig, out, name, png_dir):
    fig.savefig(os.path.join(out, name + ".svg"), metadata={"Date": None})
    if png_dir:
        fig.savefig(os.path.join(png_dir, name + ".png"), dpi=150)
    plt.close(fig)


def xgrid(ax):
    ax.grid(axis="x", which="major", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)


def row_guides(ax, n):
    for y in range(n):
        ax.axhline(y, color=GRID, linewidth=0.5, zorder=0)


_SUP = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


def _log_tick(v, _):
    if 0.01 <= v <= 100000:
        return f"{v:g}"
    e = round(math.log10(v))
    return "10" + str(e).translate(_SUP)


def log_axis(ax):
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(LogLocator(base=10))
    ax.xaxis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_formatter(FuncFormatter(_log_tick))


def family_brackets(ax, fams, x):
    """Separator between the telecommunication and the mining instances, and a bracket per family."""
    n = len(fams)
    for fam, text in (("telecom", "telecommunication"), ("mining", "open-pit mining")):
        idx = [k for k, f in enumerate(fams) if f == fam]
        if not idx:
            continue
        top, bot = n - 1 - idx[0], n - 1 - idx[-1]
        ax.annotate("", xy=(x, bot - 0.35), xytext=(x, top + 0.35), xycoords=("axes fraction", "data"),
                    arrowprops=dict(arrowstyle="-", color=AXIS, linewidth=1.0))
        ax.text(x - 0.025, (top + bot) / 2, text, transform=ax.get_yaxis_transform(), rotation=90,
                ha="center", va="center", color=INK2, fontsize=9)
    split = sum(f == "telecom" for f in fams)
    if 0 < split < n:
        ax.axhline(n - split - 0.5, color=AXIS, linewidth=0.8)


# ------------------------------------------------------------------ data
def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def benchmark_rows(results):
    """Rows of literature_fixing.csv with status ok, telecom first, then mining, by name."""
    rows = [r for r in read_csv(os.path.join(results, "literature_fixing.csv")) if r["status"] == "ok"]
    order = {"telecom": 0, "mining": 1}
    return sorted(rows, key=lambda r: (order[r["family"]], r["name"]))


def minelib_runs(results):
    runs, fails = [], []
    with open(os.path.join(results, "minelib_fixing.jsonl")) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                (runs if "variant" in r else fails).append(r)   # no "variant": the process died
    return runs, fails


def solved(r):
    return r["status"] in ("optimal", "cutoff")


def capkey(c):
    return -1.0 if c == "own" else float(c[1:])


def case_label(name, cap):
    inst = {"mclaughlin_limit": "mclaughlin"}.get(name, name)
    return f"{inst}  own" if cap == "own" else f"{inst}  α = {cap[1:]}"


def minelib_cases(runs, fails):
    """{(name, cap): {variant: [runs]}} and {(name, cap): {variant: number of failed processes}}."""
    case = defaultdict(lambda: defaultdict(list))
    fail = defaultdict(lambda: defaultdict(int))
    for r in runs:
        case[(r["name"], r["cap_label"])][r["variant"]].append(r)
    for r in fails:
        fail[(r["name"], r["cap_label"])][r["variant_req"]] += 1
    keys = sorted(set(case) | set(fail), key=lambda k: (k[0], capkey(k[1])))
    return keys, case, fail


def median_time(rs):
    """Median total time over the seeds; a timeout counts as max(time limit, its time)
    (as in minelib_fixing_summary.py).  Returns (median, the median run is a timeout)."""
    ts = sorted(r["total_s"] if solved(r) else max(TIME_LIMIT, r["total_s"]) for r in rs)
    med = statistics.median(ts)
    return med, med >= TIME_LIMIT and sum(not solved(r) for r in rs) * 2 > len(rs)


# ------------------------------------------------------------------ figures
def fig_benchmark_fixing(results, out, png):
    rows = benchmark_rows(results)
    # every LB of the main columns is a proven optimum: check it rather than assume it
    proven = all(r["grb_status"] == "optimal" and r["lb_source"] == "gurobi" for r in rows)
    lbname = "optimum" if proven else "best value found"
    series = [
        ("fix_Z_solver", f"reduced costs of the dual optimum returned by HiGHS, LB = {lbname}", "v"),
        ("fix_Z_canonical", f"canonical reduced costs, LB = {lbname}", "^"),
        ("fix_Z_best", f"strongest reduced costs, LB = {lbname}", "o"),
        ("fix_Z_best_heur", "strongest reduced costs, LB = macroitem heuristic", "s"),
    ]
    n = len(rows)
    fig, ax = plt.subplots(figsize=(7.4, 0.42 * n + 1.9))
    row_guides(ax, n)
    offs = [0.27, 0.09, -0.09, -0.27]           # first series on top, as in the legend
    for (col, label, mk), off, color in zip(series, offs, SLOT):
        xs = [100.0 * int(r[col]) / int(r["Z"]) for r in rows]
        ys = [n - 1 - k + off for k in range(n)]
        ax.scatter(xs, ys, s=40, marker=mk, color=color, edgecolors="white", linewidths=0.8,
                   label=label, zorder=3, clip_on=False)
    labels = [f"{r['name'].split('_')[0]}   |Z| = {int(r['Z']):,}" for r in rows]
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels[::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(-1.5, 100)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("items of Z fixed to 0 (% of |Z|)")
    xgrid(ax)
    family_brackets(ax, [r["family"] for r in rows], -0.30)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.36, 1.01), ncol=1, handletextpad=0.4,
              borderaxespad=0.0, labelcolor=INK)
    fig.subplots_adjust(left=0.29, right=0.97, top=1 - 1.15 / (0.42 * n + 1.9), bottom=0.55 / (0.42 * n + 1.9))
    save(fig, out, "benchmark_fixing", png)


def fig_rc_engine_speed(results, out, png):
    timing = {r["name"]: r for r in read_csv(os.path.join(results, "rc_timing.csv"))}
    rows = [timing[r["name"]] for r in benchmark_rows(results) if r["name"] in timing]
    rows += sorted((r for k, r in timing.items() if k not in {x["name"] for x in rows}), key=lambda r: r["name"])
    n = len(rows)
    cold = [float(r["sec_cold"]) for r in rows]
    tree = [float(r["sec_tree"]) for r in rows]
    h = 0.30 * n + 1.7
    fig, ax = plt.subplots(figsize=(8.0, h))
    row_guides(ax, n)
    ys = [n - 1 - k for k in range(n)]
    for y, a, b in zip(ys, cold, tree):
        ax.plot([b, a], [y, y], color=AXIS, linewidth=1.6, zorder=2, solid_capstyle="round")
    ax.scatter(cold, ys, s=34, marker="o", color=SLOT[0], edgecolors="white", linewidths=0.8, zorder=3,
               label=f"one maximum closure per item, Dinic from scratch (cold): total {sum(cold):.1f} s")
    ax.scatter(tree, ys, s=34, marker="s", color=SLOT[1], edgecolors="white", linewidths=0.8, zorder=3,
               label=f"incremental engine along a prerequisite tree (tree): total {sum(tree):.1f} s")
    log_axis(ax)
    lo = min(tree) / 1.6
    hi = max(cold) * 1.6
    ax.set_xlim(lo, hi)
    for y, a, b in zip(ys, cold, tree):
        ax.text(1.01, y, f"×{a / b:,.0f}", transform=ax.get_yaxis_transform(), va="center", ha="left",
                color=INK2, fontsize=9)
    ax.text(1.01, n - 0.35, "speed-up", transform=ax.get_yaxis_transform(), va="bottom", ha="left",
            color=INK2, fontsize=9)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{r['name'].split('_')[0]}   n = {int(r['n']):,}, m = {int(r['m']):,}" for r in rows])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlabel("time of the strongest reduced costs of all items (s, log scale)")
    xgrid(ax)
    family_brackets(ax, [r["family"] for r in rows], -0.47)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.50, 1.01), ncol=1, handletextpad=0.4, borderaxespad=0.0,
              labelcolor=INK)
    fig.subplots_adjust(left=0.40, right=0.91, top=1 - 0.75 / h, bottom=0.55 / h)
    save(fig, out, "rc_engine_speed", png)


def fig_minelib_times(results, out, png):
    runs, fails = minelib_runs(results)
    keys, case, fail = minelib_cases(runs, fails)
    n = len(keys)
    h = 0.40 * n + 2.0
    fig, (ax, axm) = plt.subplots(1, 2, figsize=(7.6, h), sharey=True, gridspec_kw={"width_ratios": [7.0, 0.9]})
    row_guides(ax, n)
    row_guides(axm, n)
    offs = dict(zip(VARIANTS, (0.26, 0.0, -0.26)))      # first variant on top, as in the legend
    for k, key in enumerate(keys):
        y0 = n - 1 - k
        for v in VARIANTS:
            y = y0 + offs[v]
            rs = case[key].get(v, [])
            if rs:
                med, timeout = median_time(rs)
                ns = sum(solved(r) for r in rs)
                if timeout:                     # open marker at the time limit
                    ax.scatter([TIME_LIMIT], [y], s=34, marker=VMARK[v], facecolors="white", edgecolors=VCOLOR[v],
                               linewidths=1.6, zorder=4, clip_on=False)
                else:
                    ax.scatter([med], [y], s=32, marker=VMARK[v], color=VCOLOR[v], edgecolors="white",
                               linewidths=0.8, zorder=4)
                if ns not in (0, len(rs)):      # some seeds solved, some not
                    x = TIME_LIMIT if timeout else med
                    left = x > 400                  # label on the free side of the marker
                    ax.text(x / 1.15 if left else x * 1.15, y, f"{ns}/{len(rs)} solved", va="center",
                            ha="right" if left else "left", fontsize=8, color=INK2, zorder=5)
            nf = fail[key].get(v, 0)
            if nf:
                axm.scatter([0.25], [y], s=40, marker="X", color=VCOLOR[v], edgecolors="white", linewidths=0.5,
                            zorder=4)
                axm.text(0.45, y, f"mem. {nf}/{nf + len(rs)}", va="center", ha="left", fontsize=8, color=INK2)
    log_axis(ax)
    ax.set_xlim(3, 2600)
    ax.axvline(TIME_LIMIT, color=INK2, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
    ax.text(TIME_LIMIT, n - 0.45, "time limit\n1800 s", ha="center", va="bottom", fontsize=8, color=INK2)
    ax.set_yticks(range(n))
    ax.set_yticklabels([case_label(*key) for key in keys][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlabel("median total time over 3 seeds (s, log scale; reduced costs included)")
    xgrid(ax)
    axm.set_xlim(0, 2.0)
    axm.set_xticks([])
    axm.spines["bottom"].set_visible(False)
    axm.spines["left"].set_visible(False)
    axm.set_xlabel("out of\nmemory")
    # instance separators
    for k in range(1, n):
        if keys[k][0] != keys[k - 1][0]:
            for a in (ax, axm):
                a.axhline(n - k - 0.5, color=AXIS, linewidth=0.8)
    handles = [Line2D([], [], marker=VMARK[v], linestyle="", color=VCOLOR[v], markeredgecolor="white",
                      markersize=6.5, label=VLABEL[v]) for v in VARIANTS]
    handles += [Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=INK2,
                       markeredgewidth=1.6, markersize=6.5,
                       label="open marker: the median run is stopped by the time limit (drawn at 1800 s)"),
                Line2D([], [], marker="X", linestyle="", color=INK2, markersize=7,
                       label="mem. k/3: the Gurobi process failed (out of memory) for k of the 3 seeds")]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.30, 1.05), ncol=1, handletextpad=0.4,
              borderaxespad=0.0, labelcolor=INK)
    fig.subplots_adjust(left=0.235, right=0.98, top=1 - 1.6 / h, bottom=0.75 / h, wspace=0.04)
    save(fig, out, "minelib_times", png)


def fig_minelib_solved(results, out, png):
    runs, fails = minelib_runs(results)
    keys, case, fail = minelib_cases(runs, fails)
    full = [k for k in keys if all(case[k].get(v) for v in VARIANTS)]
    rest = [k for k in keys if k not in full]

    def counts(ks):
        out_ = {}
        for v in VARIANTS:
            rs = [r for k in ks for r in case[k].get(v, [])]
            out_[v] = (sum(solved(r) for r in rs), sum(not solved(r) for r in rs), sum(fail[k].get(v, 0) for k in ks))
        return out_

    A, B = counts(full), counts(rest)
    seeds = sorted({r["seed"] for r in runs} | {r["seed"] for r in fails})
    totA = len(full) * len(seeds)
    totB = len(rest) * len(seeds)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 3.0), sharey=True, gridspec_kw={"width_ratios": [3.0, 1.0]})
    ys = {v: 2 - i for i, v in enumerate(VARIANTS)}
    segs = (("solved", GOOD, "#ffffff"), ("time limit", WARNING, "#0b0b0b"), ("out of memory", CRITICAL, "#ffffff"))

    def bars(ax, C, tot):
        for v in VARIANTS:
            left = 0
            for (name, col, txt), val in zip(segs, C[v]):
                if val:
                    ax.barh(ys[v], val, left=left, height=0.62, color=col, edgecolor="white", linewidth=1.5)
                    ax.text(left + val / 2, ys[v], str(val), ha="center", va="center", color=txt, fontsize=9,
                            fontweight="bold")
                left += val
        ax.set_xlim(0, tot)
        xgrid(ax)

    bars(a1, A, totA)
    bars(a2, B, totB)
    a1.set_yticks([ys[v] for v in VARIANTS])
    a1.set_yticklabels([VSHORT[v] for v in VARIANTS])
    a1.set_xlabel(f"runs on the {len(full)} cases where all three variants ran\n"
                  f"({len(full)} cases × {len(seeds)} seeds = {totA} runs per variant)")
    rest_txt = "\n".join(case_label(*k).replace("  ", ", ") for k in rest)
    a2.set_xlabel(f"runs on the other {len(rest)} cases:\n{rest_txt}", fontsize=9)
    a2.set_xticks(range(0, totB + 1, 3))
    handles = [plt.Rectangle((0, 0), 1, 1, color=col, label=name) for name, col, _ in segs]
    a1.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=3, borderaxespad=0.0,
              labelcolor=INK)
    fig.subplots_adjust(left=0.19, right=0.97, top=0.87, bottom=0.33, wspace=0.08)
    save(fig, out, "minelib_solved", png)


def fig_minelib_gaps(results, out, png):
    runs, fails = minelib_runs(results)
    keys, case, fail = minelib_cases(runs, fails)
    keys = [k for k in keys if any(not solved(r) for v in VARIANTS for r in case[k].get(v, []))]
    n = len(keys)
    h = 0.55 * n + 2.0
    fig, ax = plt.subplots(figsize=(7.6, h))
    row_guides(ax, n)
    offs = dict(zip(VARIANTS, (0.28, 0.0, -0.28)))      # first variant on top, as in the legend
    nun = defaultdict(int)
    no_incumbent = 0
    for k, key in enumerate(keys):
        y0 = n - 1 - k
        root = []
        for v in VARIANTS:
            rs = sorted((r for r in case[key].get(v, []) if not solved(r)), key=lambda r: r["seed"])
            for j, r in enumerate(rs):
                nun[v] += 1
                if r["final_gap"] is None:
                    no_incumbent += 1
                    continue
                y = y0 + offs[v] - 0.08 * (j - (len(rs) - 1) / 2)    # seeds side by side
                ax.scatter([100.0 * r["final_gap"]], [y], s=26, marker=VMARK[v], color=VCOLOR[v],
                           edgecolors="white", linewidths=0.7, zorder=4)
                # a bound above the LP relaxation value: the root LP was not solved
                if r["bound"] is not None and r["bound"] > r["z_lp"] * (1 + 1e-9):
                    root.append((100.0 * r["final_gap"], y))
        if root:
            x = max(g for g, _ in root)
            ax.text(x / 1.5, y0 + offs["base"], "root LP not solved: bound above the LP value", ha="right",
                    va="center", fontsize=8, color=INK2)
    log_axis(ax)
    ax.set_xlim(1e-5, 3e4)
    ax.set_yticks(range(n))
    ax.set_yticklabels([case_label(*key) for key in keys][::-1])
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlabel("exit gap of each unsolved run (%, log scale)")
    xgrid(ax)
    for k in range(1, n):
        if keys[k][0] != keys[k - 1][0]:
            ax.axhline(n - k - 0.5, color=AXIS, linewidth=0.8)
    handles = [Line2D([], [], marker=VMARK[v], linestyle="", color=VCOLOR[v], markeredgecolor="white",
                      markersize=6.5, label=f"{VLABEL[v]}: {nun[v]} unsolved runs") for v in VARIANTS]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.24, 1.02), ncol=1, handletextpad=0.4,
              borderaxespad=0.0, labelcolor=INK)
    if no_incumbent:
        ax.text(1.0, -0.12, f"{no_incumbent} unsolved runs without an incumbent are not drawn",
                transform=ax.transAxes, ha="right", fontsize=8, color=INK2)
    fig.subplots_adjust(left=0.21, right=0.97, top=1 - 0.95 / h, bottom=0.6 / h)
    save(fig, out, "minelib_gaps", png)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(RESULTS, "figures"), help="output directory of the SVG files")
    ap.add_argument("--results", default=RESULTS, help="directory of the raw results")
    ap.add_argument("--png", default="", help="also write PNG previews to this directory")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.png:
        os.makedirs(a.png, exist_ok=True)
    setup_style()
    fig_benchmark_fixing(a.results, a.out, a.png)
    fig_rc_engine_speed(a.results, a.out, a.png)
    fig_minelib_times(a.results, a.out, a.png)
    fig_minelib_solved(a.results, a.out, a.png)
    fig_minelib_gaps(a.results, a.out, a.png)
    print(f"figures written to {a.out}")


if __name__ == "__main__":
    main()

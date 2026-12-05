"""Figures of the computational results, drawn from the raw results only.

Every figure is computed from the files in ``experiments/results/``; no number
is typed by hand.

* ``benchmark_fixing.svg``  (``literature_fixing.csv``): per PCKP benchmark
  instance, the share of the items of Z fixed to 0 by the reduced costs of the
  dual optimum returned by HiGHS, by the canonical and by the strongest reduced
  costs, against the optimum, and by the strongest ones against the macroitem
  heuristic;
* ``rc_engine_speed.svg``  (``rc_timing.csv``): per benchmark instance, the time
  of the strongest reduced costs by one maximum closure per item (``cold``) and
  by the incremental C++ engine (``tree``).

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
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")

# ------------------------------------------------------------------ style
# Categorical slots in a fixed order (validated for colour-vision deficiencies);
# every series also has its own marker shape, so colour never carries identity alone.
SLOT = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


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
    print(f"figures written to {a.out}")


if __name__ == "__main__":
    main()

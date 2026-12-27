"""Data of the website in ``site/``: the numbers of the paper, the running example and the
ten MineLib mines of the campaign, with their macroitems and their best solutions.

    ./get_instances.sh                  # the MineLib instances (once)
    python tools/build_site_data.py     # writes site/data/site-data.js, site/data/mines/*.js and
                                        # site/data/fig_profiles_v32.svg (Figure 3, needs pdftocairo)

Nothing is rerun.  The numbers quoted by the site are the macros of version 3.2 of the paper, read
from ``experiments/campaign_v32/tables`` and ``experiments/campaign_v32/benchmark_i7/tables``; the
per-case results come from ``experiments/campaign_v32/tables/cases_v32.json`` (written by
``analyze_v32.py`` from the raw results of the v3.2 campaign).  The best integer plans are those of
the version 3.1 campaign (``experiments/campaign/results``), which define the strong lower bound.  For each mine the script computes the
canonical sequence and certifies it in exact arithmetic (as the campaign does before fixing),
and takes for each capacity the best solution of the campaign, the one that defines the
strong lower bound in ``strong_lb.tsv``.  Each solution is checked again here (every
precedence, the capacity, the value, in exact arithmetic) before it is written.

The data are written as JavaScript (``window.PCKP = ...``) so that the pages also work when
opened from a file.  The block data of a mine are one base64 string: x, y, z (one byte each),
the 0-based index of the macroitem of each block (two bytes, little endian), then one packed
bit vector (numpy ``packbits``, big-endian bit order) per capacity with its best solution.
MineLib (Espinoza et al. 2013) is distributed under CC BY-SA 3.0; the derived data written
here (macroitems and solutions of its instances) are distributed under the same licence.
"""
import base64
import bisect
import csv
import itertools
import json
import os
import re
import sys
from fractions import Fraction

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "experiments"), os.path.join(ROOT, "experiments", "campaign")]

from macroitems import canonical_path, running_example                    # noqa: E402
from macroitems.fixing import exact_canonical_path, exact_data, exact_heuristic   # noqa: E402
from minelib_common import load                                           # noqa: E402
import stats                                                              # noqa: E402
from forest_fixing_table import summarize as forest_summary                 # noqa: E402
from certify_incumbents import certify                                    # noqa: E402

OUT = os.path.join(ROOT, "site", "data")
V32 = os.path.join(ROOT, "experiments", "campaign_v32")
TABLES = os.path.join(V32, "benchmark_i7", "tables")
BENCH = os.path.join(V32, "benchmark_i7")
CAMPAIGN = os.path.join(ROOT, "experiments", "campaign")
MINELIB = os.path.join(ROOT, "instances_raw", "minelib")
CASES_V32 = json.load(open(os.path.join(V32, "tables", "cases_v32.json")))


def macros():
    """Every \\newcommand{\\name}{\\gen{value}} of the generated macro files."""
    out = {}
    for f in sorted(os.listdir(TABLES)):
        if f.endswith("_macros.tex"):
            for name, val in re.findall(r"\\newcommand\{\\(\w+)\}\{\\gen\{(.*)\}\}", open(os.path.join(TABLES, f)).read()):
                out[name] = val.replace("{,}", ",")
    for f in ("numbers_v32_data.tex", "numbers_highs_i7.tex", "numbers_v32_profile.tex"):
        for name, val in re.findall(r"\\newcommand\{\\(\w+)\}\{([^{}]*)\}", open(os.path.join(V32, "tables", f)).read()):
            out[name] = val
    return out


def example():
    """The 8-item running example; positions as in Figure 1 of the paper (items 1..8)."""
    inst = running_example()
    pos = [(0, 0), (3.6, 0), (7.2, 0), (10.8, 0), (1.8, -3.4), (5.4, -3.4), (9, -3.4), (5.4, -6.8)]
    return {"p": [int(v) for v in inst.p], "w": [int(v) for v in inst.w],
            "arcs": [[int(i), int(j)] for i, j in np.asarray(inst.arcs).tolist()], "pos": pos}


def benchmark():
    """Per instance of the PCKP benchmark: our results only (the data are not ours)."""
    rows = [r for r in csv.DictReader(l for l in open(os.path.join(BENCH, "literature_fixing.csv"))
                                      if not l.startswith("#")) if r["status"] == "ok"]
    pct = lambda r, k: round(100 * int(r[k]) / int(r["Z"]), 1) if int(r["Z"]) else 0.0
    out = []
    for r in sorted(rows, key=lambda r: (r["family"] != "telecom", r["name"])):
        lb = float(r["lb"])
        out.append({"name": r["name"].split("_")[0], "file": r["name"], "family": r["family"],
                    "n": int(r["n"]), "m": int(r["m"]), "k": int(r["k"]), "H": int(r["H"]), "Z": int(r["Z"]),
                    "dimDual": int(r["dim_dual"]), "gap": round(100 * (float(r["z_lp"]) - lb) / abs(lb), 1),
                    "solver": pct(r, "fix_Z_solver"), "canonical": pct(r, "fix_Z_canonical"),
                    "best": pct(r, "fix_Z_best"), "bestHeur": pct(r, "fix_Z_best_heur"),
                    "gain": float(r["rc_gain_median"]) if r["rc_gain_median"] else None})
    return out


def forests():
    """The nine classes of random forests, aggregated and rounded exactly as in Table S1 of version v2.3 of the paper
    (experiments/forest_fixing_table.py): shares of the items of Z and F over the 30 instances of a class
    taken together, mean gaps, and the shares of instances with k0 > 1 and with no critical class."""
    rows = [r for r in csv.DictReader(l for l in open(os.path.join(BENCH, "forest_fixing.csv"))
                                      if not l.startswith("#"))]
    out = []
    for s in forest_summary(rows)[0]:
        out.append({"orient": s["orient"], "profits": s["profits"], "N": s["N"],
                    "gapLp": float(f"{s['gap_lp']:.2f}"), "gapHeur": float(f"{s['gap_heur']:.2f}"),
                    "zSolver": float(f"{s['Zs']:.1f}"), "zBest": float(f"{s['Zb']:.1f}"),
                    "fSolver": float(f"{s['Fs']:.1f}"), "fBest": float(f"{s['Fb']:.1f}"),
                    "multi": float(f"{s['multi']:.0f}"), "noCrit": float(f"{s['nocrit']:.0f}")})
    return out


def strong_sources():
    out = {}
    for line in open(os.path.join(CAMPAIGN, "results", "strong_lb.tsv")):
        if not line.startswith("#") and line.strip():
            f = line.rstrip("\n").split("\t")
            out[(f[0], f[1])] = {"exact": Fraction(f[2]), "source": f[4], "found": f[5], "proven": f[6] == "yes"}
    return out


def coordinates(name, n):
    xyz = np.zeros((n, 3), dtype=np.int64)
    for line in open(os.path.join(MINELIB, name + ".blocks")):
        t = line.split()
        if t:
            xyz[int(t[0])] = (int(t[1]), int(t[2]), int(t[3]))
    xyz -= xyz.min(axis=0)
    assert xyz.max() < 256, name
    return xyz


def mine(name, cases, runs, strong):
    inst, scale, _ = load(os.path.join(MINELIB, name))
    fpath = canonical_path(inst)
    path = exact_canonical_path(inst, fpath)[0]
    n = inst.n
    r_of = np.zeros(n, dtype=np.uint16)
    for r, I in enumerate(path.macroitems):
        r_of[I] = r
    xyz = coordinates(name, n)
    arcs = np.asarray(inst.arcs)
    up = float(np.mean(xyz[arcs[:, 1], 2] > xyz[arcs[:, 0], 2]))       # prerequisites lie above
    # exact profits and weights of the macroitems: the data of some mines are decimal numbers that
    # scaled_to_integers leaves as they are (scale 1), so they must not be truncated to integers
    pE, wE = exact_data(inst)
    pI = [sum((pE[i] for i in I.tolist()), Fraction(0)) for I in path.macroitems]
    wI = [sum((wE[i] for i in I.tolist()), Fraction(0)) for I in path.macroitems]
    W = list(itertools.accumulate(wI, initial=Fraction(0)))
    q = int(path.q)
    bits, xs, out_cases = [], [], []
    for c in cases:
        cap = Fraction(c["c"]).limit_denominator(1)
        h = bisect.bisect_right(W, cap)                                 # W[h-1] <= c < W[h]
        theta = (cap - W[h - 1]) / wI[h - 1]
        zlp = sum(pI[:h - 1]) + theta * pI[h - 1]
        s = strong[(name, c["cap"])]
        src = s["source"]
        if src == "heuristic":
            x = exact_heuristic(inst, path, float(cap))[1].astype(bool)
        else:
            g, seed = src.split(" seed ")
            sol = runs[(name, c["cap"], g, int(seed))]["solution"]
            x = np.unpackbits(np.load(os.path.join(CAMPAIGN, "results", "solutions", sol)))[:n].astype(bool)
        assert certify(inst, x, float(cap)) == s["exact"], (name, c["cap"])
        bits.append(np.packbits(x))
        xs.append(x)
        v32 = CASES_V32["cases"][f"{name} {c['cap']}"]
        out_cases.append({
            "alpha": c["alpha"], "c": float(cap) / scale, "h": h, "theta": float(theta),
            "zlp": float(zlp) / scale, "best": float(s["exact"]) / scale, "proven": s["proven"],
            "source": src, "dug": int(x.sum()), "inLP": int(np.sum(r_of < h - 1)),
            "gap": float(100 * (zlp - s["exact"]) / abs(s["exact"])),
            "fixed": v32["fixed"], "time": v32["time"], "solved": v32["solved"],
            "partial": v32.get("partial", {}), "easy": v32["easy"]})
    # thumbnail: per column (x, y), the top of the model and the bottom of the best pit at alpha = 0.25
    X, Y = int(xyz[:, 0].max()) + 1, int(xyz[:, 1].max()) + 1
    top = np.zeros((X, Y), dtype=np.uint8)
    np.maximum.at(top, (xyz[:, 0], xyz[:, 1]), (xyz[:, 2] + 1).astype(np.uint8))
    x = xs[[c["alpha"] for c in cases].index(0.25)]
    bottom = top.copy()
    np.minimum.at(bottom, (xyz[x, 0], xyz[x, 1]), xyz[x, 2].astype(np.uint8))
    thumb = base64.b64encode(top.T.tobytes() + bottom.T.tobytes()).decode()   # row-major in y
    blob = (xyz[:, 0].astype(np.uint8).tobytes() + xyz[:, 1].astype(np.uint8).tobytes()
            + xyz[:, 2].astype(np.uint8).tobytes() + r_of.astype("<u2").tobytes() + b"".join(b.tobytes() for b in bits))
    return {"name": name, "n": n, "m": int(inst.m), "scale": scale, "dims": [int(v) + 1 for v in xyz.max(axis=0)],
            "up": round(up, 3), "k": int(path.k), "q": q,
            "macro": [[float(wI[r] / scale), float(pI[r] / scale)] for r in range(len(wI))],
            "cases": out_cases, "thumb": thumb, "blocks": base64.b64encode(blob).decode()}


def js(var, obj):
    return f"window.{var} = " + json.dumps(obj, separators=(",", ":")) + ";\n"


def main():
    os.makedirs(os.path.join(OUT, "mines"), exist_ok=True)
    runs = stats.load()
    case_list = stats.cases()
    strong = strong_sources()
    names = list(dict.fromkeys(c["instance"] for c in case_list))
    mines = []
    for name in names:
        m = mine(name, [c for c in case_list if c["instance"] == name], runs, strong)
        with open(os.path.join(OUT, "mines", name + ".js"), "w") as f:
            f.write("window.PCKP_MINES = window.PCKP_MINES || {};\n"
                    f"window.PCKP_MINES[{json.dumps(name)}] = " + json.dumps(m, separators=(",", ":")) + ";\n")
        mines.append({k: v for k, v in m.items() if k not in ("blocks", "macro")})
        print(f"{name}: n={m['n']} k={m['k']} q={m['q']} up={m['up']} "
              f"{os.path.getsize(os.path.join(OUT, 'mines', name + '.js')) // 1024} KB", flush=True)
    data = {"macros": macros(), "example": example(), "benchmark": benchmark(), "forests": forests(), "mines": mines}
    with open(os.path.join(OUT, "site-data.js"), "w") as f:
        f.write("// generated by tools/build_site_data.py -- do not edit\n" + js("PCKP", data))
    # Figure 3 of the paper (fig_profiles_v32.py) as SVG for the results page
    import subprocess
    subprocess.run(["pdftocairo", "-svg", os.path.join(V32, "tables", "fig_profiles_v32.pdf"),
                    os.path.join(OUT, "fig_profiles_v32.svg")], check=True)
    print("site/data/site-data.js:", os.path.getsize(os.path.join(OUT, "site-data.js")) // 1024, "KB")


if __name__ == "__main__":
    main()

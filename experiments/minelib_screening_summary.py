"""Compact view of the MineLib screening (results/minelib_screening/*.jsonl).

One line per (instance, capacity, lower bound): n, alpha, relative gap, the share of the
variables fixed by the ordinary (canonical) reduced costs and by the strongest ones
(directly / by lifting / by propagation), the free variables and arcs left, and the
preprocessing work of full, selective and threshold (maximum flows, seconds).

    python experiments/minelib_screening_summary.py [--grid] [--csv out.csv]
"""
import argparse
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def rows(grid_only=False):
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "results/minelib_screening/*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            if r.get("status") != "ok" or (grid_only and not r.get("grid")):
                continue
            n = r["n"]
            rc, full, sel, thr = r["rc"], r["full"], r["selective"], r["threshold"]
            out.append(dict(
                name=r["name"], cap=r["cap"], alpha=round(r["alpha"], 4), lb=r["lb_kind"], lb_source=r["lb_source"],
                n=n, m=r["m"], k=r["k"], repaired=r["repair"]["failed"] + r["repair"]["merged"],
                H=r["H"], gap_rel=r["gap_rel"],
                rc_pct=100 * (rc["fixed0"] + rc["fixed1"]) / n,
                best_pct=100 * (full["fixed0"] + full["fixed1"]) / n,
                lift_pct=100 * ((full["fixed0"] + full["fixed1"]) - (rc["fixed0"] + rc["fixed1"])) / n,
                free=full["free"], free_arcs=full["free_arcs"],
                runs_full=full["runs"], runs_sel=sel["runs"], runs_thr=thr["runs"], early_thr=thr["early"],
                s_rc=rc["seconds"], s_full=full["seconds"], s_sel=sel["seconds"], s_thr=thr["seconds"],
                eng_full=full["base_seconds"] + full["lift_seconds"], eng_sel=sel["base_seconds"] + sel["lift_seconds"],
                eng_thr=thr["base_seconds"] + thr["lift_seconds"],
                path_s=r["path_s"], certify_s=r["certify_s"], heur_s=r["heur_s"],
                agree=r["methods_agree"] and r["rc_subset_full"],
                z_float_minus_exact=r["z_lp_float_path"] - r["z_lp"] if r.get("z_lp_float_path") is not None else None))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", action="store_true", help="only the homogeneous grid and the library capacity")
    ap.add_argument("--csv")
    a = ap.parse_args()
    rs = rows(a.grid)
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rs[0]))
            w.writeheader()
            w.writerows(rs)
    print(f"{'instance':17}{'cap':7}{'LB':3}{'n':>8}{'gap%':>8}{'rc%':>7}{'best%':>7}{'lift%':>7}{'free':>8}"
          f"{'runsF':>8}{'runsS':>8}{'runsT':>8}{'tF':>7}{'tS':>7}{'tT':>7}{'ok':>4}")
    for r in rs:
        print(f"{r['name']:17}{r['cap']:7}{r['lb']:3}{r['n']:8d}{100 * r['gap_rel']:8.3f}{r['rc_pct']:7.1f}"
              f"{r['best_pct']:7.1f}{r['lift_pct']:7.1f}{r['free']:8d}{r['runs_full']:8d}{r['runs_sel']:8d}"
              f"{r['runs_thr']:8d}{r['eng_full']:7.2f}{r['eng_sel']:7.2f}{r['eng_thr']:7.2f}{'y' if r['agree'] else 'N':>4}")


if __name__ == "__main__":
    main()

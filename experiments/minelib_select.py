"""Proposed benchmark of the fixing campaign, selected from the screening by explicit rules.

Universe: the grid capacities floor(alpha w(M_q)), alpha in {0.05, 0.10, 0.25, 0.50, 0.75},
and the library capacity, of the MineLib instances with n >= N_MIN, with the Heuristic LB.

* lift  = share of the variables fixed by the strongest reduced costs minus the share
          fixed by the ordinary (canonical) ones;
* favourable cases: lift >= FAV; per instance at most two, the smallest and the largest
  alpha among its favourable capacities (spread over the capacity);
* the zuck_* instances (one deposit at three resolutions) count as one family, capped at
  ZUCK_CAP cases (larger instances first);
* unfavourable cases: lift < UNFAV; one of each kind, the largest instance of the kind:
  (a) nothing is fixed (lift < 1 and ordinary < 1), (b) the ordinary reduced costs already
  fix most variables (ordinary >= 50), (c) little lifting on a weak bound (otherwise).

    python experiments/minelib_select.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minelib_screening_summary import rows  # noqa: E402

N_MIN, FAV, UNFAV, ZUCK_CAP = 5000, 20.0, 5.0, 4


def select():
    rs = [r for r in rows(grid_only=True) if r["lb"] == "H" and r["n"] >= N_MIN]
    by = {}
    for r in rs:
        by.setdefault(r["name"], []).append(r)
    fav = []
    for name in sorted(by, key=lambda x: -by[x][0]["n"]):
        f = sorted((r for r in by[name] if r["lift_pct"] >= FAV), key=lambda r: r["alpha"])
        pick = [f[0], f[-1]] if len(f) >= 2 else f
        fav += pick
    zuck = [r for r in fav if r["name"].startswith("zuck")]
    keep_z = []
    for r in zuck:                                  # larger instances first (fav is sorted by n)
        if len(keep_z) < ZUCK_CAP:
            keep_z.append(r)
    fav = [r for r in fav if not r["name"].startswith("zuck")] + keep_z
    unf = [r for r in rs if r["lift_pct"] < UNFAV]
    kinds = {
        "nothing fixed": [r for r in unf if r["lift_pct"] < 1 and r["rc_pct"] < 1],
        "ordinary suffices": [r for r in unf if r["rc_pct"] >= 50],
        "weak bound, little lifting": [r for r in unf if not (r["lift_pct"] < 1 and r["rc_pct"] < 1)
                                       and r["rc_pct"] < 50],
    }
    chosen_unf = []
    for kind, cand in kinds.items():
        cand = [r for r in cand if r["name"] not in {u["name"] for u in chosen_unf}]
        if cand:
            r = max(cand, key=lambda r: (r["n"], -r["alpha"]))
            chosen_unf.append(dict(r, kind=kind))
    return fav, chosen_unf


def main():
    fav, unf = select()
    print(f"{'instance':17}{'cap':7}{'alpha':>7}{'n':>8}{'gap%':>9}{'rc%':>7}{'best%':>7}{'lift':>7}{'free':>8}  kind")
    for r in fav + unf:
        print(f"{r['name']:17}{r['cap']:7}{r['alpha']:7.3f}{r['n']:8d}{100 * r['gap_rel']:9.4f}{r['rc_pct']:7.1f}"
              f"{r['best_pct']:7.1f}{r['lift_pct']:7.1f}{r['free']:8d}  {r.get('kind', 'favourable')}")
    k = len(fav) + len(unf)
    same = sum(1 for r in fav + unf if r["rc_pct"] == 0)
    print(f"\n{k} cases; RC-H fixes nothing (identical to BASE, not rerun) on {same}")


if __name__ == "__main__":
    main()

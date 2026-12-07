"""Write the PCKP benchmark .lp.dat files with the item numbering of our runs.

``get_instances.sh`` writes each ``.lp.dat`` from the official ``.lp`` file, numbering
the items as the ``.lp`` file does (item i is variable x{i+1}).  On the ten telecom
instances A-J that is the numbering of the files read by our runs; on the other 13
(K-W) our files number the same items differently.  The instance is the same: the
item bijection preserves profits, weights, the capacity and every precedence arc,
which this script checks.

``pckp_run_numbering/<name>.txt`` holds, on line i, the index in the ``.lp`` file of
item i of our run file: index data only, none of the benchmark's values.  The script
copies ``instances_raw/pckp_benchmark/`` to ``instances_raw/pckp_benchmark_runs/``,
rewrites the 13 files in our numbering and checks every ``.lp.dat`` against
``pckp_run_sha256.txt``: the result is byte for byte the input of our runs.

    python tools/pckp_run_numbering.py                # called by get_instances.sh
    python tools/pckp_run_numbering.py --check-maps   # the maps alone (no instances needed)
"""
import hashlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "tools", "pckp_run_numbering")
SOURCE = os.path.join(ROOT, "instances_raw", "pckp_benchmark")
TARGET = os.path.join(ROOT, "instances_raw", "pckp_benchmark_runs")
FAMILY = {"K": "telecom"}            # the other relabelled instances are mining


def read_map(name):
    with open(os.path.join(MAPS, name + ".txt")) as f:
        sigma = [int(x) for x in f.read().split()]
    if sorted(sigma) != list(range(len(sigma))):
        raise SystemExit(f"{name}: the map is not a permutation")
    if len(sigma) != int(name.split("_")[1]):
        raise SystemExit(f"{name}: the map has {len(sigma)} items")
    return sigma


def parse(path):
    with open(path) as f:
        lines = f.read().split("\n")
    n, m = (int(x) for x in lines[0].split("\t")[:2])
    items = {}
    for line in lines[1:1 + n]:
        t = line.split("\t")
        k = int(t[3])
        items[int(t[0])] = (t[1], t[2], [int(x) for x in t[5:5 + k]])
    return lines[0], n, m, items


def renumber(source, target, sigma):
    head, n, m, items = parse(source)
    inv = [0] * n
    for i, s in enumerate(sigma):
        inv[s] = i
    rows = [head]
    arcs = set()
    for i in range(n):
        p, w, preds = items[sigma[i]]
        preds = sorted(inv[j] for j in preds)
        arcs.update((i, j) for j in preds)
        rows.append("\t".join([str(i), p, w, str(len(preds)), ""] + [str(j) for j in preds]) + "\t")
    # the same instance: profits and weights are carried over, and the arcs map one to one
    if len(arcs) != m or {(sigma[i], sigma[j]) for i, j in arcs} != {
            (i, j) for i, (_, _, preds) in items.items() for j in preds}:
        raise SystemExit(f"{os.path.basename(source)}: the arcs do not map one to one")
    with open(target, "w") as f:
        f.write("\n".join(rows) + "\n\n")      # blank last line, as in the files used


def main():
    names = sorted(f[:-4] for f in os.listdir(MAPS) if f.endswith(".txt"))
    maps = {name: read_map(name) for name in names}
    if "--check-maps" in sys.argv:
        print(f"{len(maps)} maps, each a permutation of its items")
        return
    if os.path.exists(TARGET):
        shutil.rmtree(TARGET)
    shutil.copytree(SOURCE, TARGET)
    for name, sigma in maps.items():
        family = FAMILY.get(name[0], "mining")
        path = os.path.join(TARGET, family, name + ".lp.dat")
        renumber(os.path.join(SOURCE, family, name + ".lp.dat"), path, sigma)
    bad = 0
    with open(os.path.join(ROOT, "tools", "pckp_run_sha256.txt")) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            digest, rel = line.split()
            with open(os.path.join(ROOT, "instances_raw", rel), "rb") as g:
                if hashlib.sha256(g.read()).hexdigest() != digest:
                    bad += 1
                    print("MISMATCH", rel)
    if bad:
        raise SystemExit(f"{bad} files differ from the files of our runs")
    print(f"instances_raw/pckp_benchmark_runs: 23 files identical to the input of our runs "
          f"({len(maps)} renumbered)")


if __name__ == "__main__":
    main()

"""Write the .lp.dat file of a PCKP benchmark instance from its official .lp file.

The experiments read the tab-separated .dat format (macroitems.formats.read_pckp_dat).  The
official distribution of the benchmark (University of Newcastle, see docs/reproducing.md)
contains only the CPLEX LP files; this script converts them, keeping the numbering of the
LP file (item i is variable x{i+1}).

    python tools/pckp_dat_from_lp.py FILE.lp [FILE.lp ...]     # writes FILE.lp.dat next to each
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from macroitems.formats import read_pckp_lp  # noqa: E402


def num(x):
    return f"{x:.6f}"


def convert(path_lp):
    inst = read_pckp_lp(path_lp)
    cap = inst.meta["capacity"]
    preds = [[] for _ in range(inst.n)]
    for i, j in inst.arcs.tolist():         # arc (i, j): j is a prerequisite of i
        preds[i].append(j)
    lines = [f"{inst.n}\t{inst.arcs.shape[0]}\t{num(cap)}\t"]
    for i in range(inst.n):
        lines.append("\t".join([str(i), num(inst.p[i]), num(inst.w[i]), str(len(preds[i])), ""]
                               + [str(j) for j in sorted(preds[i])]) + "\t")
    with open(path_lp + ".dat", "w") as f:
        f.write("\n".join(lines) + "\n\n")      # blank last line, as in the files used


if __name__ == "__main__":
    for p in sys.argv[1:]:
        convert(p)

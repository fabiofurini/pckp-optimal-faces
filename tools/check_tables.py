"""Regenerate every table and macro file from the raw results into a
temporary directory and compare it with experiments/results/tables/ (the
comment lines naming the generating command are ignored).  No solver is run
and nothing in the repository is overwritten.  Exit status 1 on a difference.

    python tools/check_tables.py
"""
import os
import subprocess
import sys
import tempfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(root, "experiments", "results")
T = os.path.join(R, "tables")
py = sys.executable
with tempfile.TemporaryDirectory() as tmp:
    o = lambda f: os.path.join(tmp, f)
    jobs = [
        ["forest_fixing_table.py", f"{R}/forest_fixing.csv", "--rows", o("forest_fixing.tex"),
         "--macros", o("forest_fixing_macros.tex")],
        ["literature_fixing_table.py", f"{R}/literature_fixing.csv", "--rc-timing", f"{R}/rc_timing.csv",
         "--rows", o("literature_fixing.tex"), "--macros", o("literature_fixing_macros.tex")],
        ["bb_table.py", f"{R}/rc_timing.csv", f"{R}/bb_fixing.csv", "--rows", o("bb_fixing.tex"),
         "--macros", o("bb_fixing_macros.tex")],
        ["minelib_fixing_table.py", f"{R}/minelib_fixing.jsonl", "--summary", o("minelib_fixing_summary.tex"),
         "--rows", o("minelib_fixing.tex"), "--seeds", o("minelib_fixing_seeds.tex"),
         "--macros", o("minelib_fixing_macros.tex")],
    ]
    for j in jobs:
        subprocess.run([py, os.path.join(root, "experiments", j[0]), *j[1:]], check=True,
                       stdout=subprocess.DEVNULL, cwd=os.path.join(root, "experiments"))
    subprocess.run([py, os.path.join(root, "experiments", "campaign", "tables.py"), "--out", tmp,
                    "--prefix", "campaign_"], check=True, stdout=subprocess.DEVNULL)
    strip = lambda p: [l for l in open(p) if not l.startswith("% generated")]
    bad = 0
    for f in sorted(os.listdir(tmp)):
        same = os.path.exists(os.path.join(T, f)) and strip(os.path.join(T, f)) == strip(o(f))
        print(("same     " if same else "DIFFERS  ") + f)
        bad += not same
print("all tables reproduced" if not bad else f"{bad} table(s) differ")
sys.exit(1 if bad else 0)

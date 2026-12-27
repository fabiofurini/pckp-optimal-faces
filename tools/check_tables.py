"""Regenerate every table and macro file from the raw results into a
temporary directory and compare it with experiments/results/tables/ and
experiments/campaign_v32/tables/ (the
comment lines naming the generating command are ignored).  No solver is run
and nothing in the repository is overwritten.  Exit status 1 on a difference.

    python tools/check_tables.py
"""
import os
import shutil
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
    ]
    for j in jobs:
        subprocess.run([py, os.path.join(root, "experiments", j[0]), *j[1:]], check=True,
                       stdout=subprocess.DEVNULL, cwd=os.path.join(root, "experiments"))
    subprocess.run([py, os.path.join(root, "experiments", "campaign", "tables.py"), "--out", tmp,
                    "--prefix", "campaign_"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([py, os.path.join(root, "tools", "minelib_cases_table.py"), "--out", o("minelib_cases.tex")],
                   check=True, stdout=subprocess.DEVNULL)
    strip = lambda p: [l for l in open(p) if not l.startswith("% generated")]
    bad = 0
    for f in sorted(os.listdir(tmp)):
        if os.path.isdir(o(f)):
            continue
        same = os.path.exists(os.path.join(T, f)) and strip(os.path.join(T, f)) == strip(o(f))
        print(("same     " if same else "DIFFERS  ") + f)
        bad += not same
    # version 3.2 of the paper: experiments/campaign_v32/tables (i7 campaign, PCKP benchmark and HiGHS
    # comparison, all on the i7-12700) and, for reference, tables_i5 (the earlier i5-14500T campaign)
    V = os.path.join(root, "experiments", "campaign_v32")
    # the figure of Section 6.3 needs matplotlib, LaTeX and pdftoppm (to compare renderings); without them
    # only its numbers are regenerated and compared
    import importlib.util
    figure = (importlib.util.find_spec("matplotlib") is not None and shutil.which("latex") is not None
              and shutil.which("pdftoppm") is not None)
    fig = ["fig_profiles_v32.py"] + ([] if figure else ["--numbers-only"])
    for sub, extra, scripts in (("tables", [], ("analyze_v32.py", fig, "bench_macros_v32.py", "highs_i7_macros.py")),
                                ("tables_i5", ["--i5"], ("analyze_v32.py", "bench_macros_v32.py"))):
        t32 = o("v32_" + sub)
        os.makedirs(t32)
        for s in scripts:
            s, args = (s[0], s[1:]) if isinstance(s, list) else (s, [])
            subprocess.run([py, os.path.join(V, s)] + args + extra, check=True, stdout=subprocess.DEVNULL,
                           env=dict(os.environ, V32_TABLES=t32))
        if sub == "tables" and not figure:
            print("skipped  campaign_v32/tables/fig_profiles_v32.pdf (needs matplotlib, LaTeX and pdftoppm)")
        for f in sorted(os.listdir(t32)):
            if f.endswith(".pdf"):     # the figure: same rendering (the embedded font subsets get random
                # names, so the bytes differ from run to run); its numbers are in numbers_v32_profile.tex
                png = lambda p: subprocess.run(["pdftoppm", "-r", "100", "-png", "-singlefile", p],
                                               check=True, capture_output=True).stdout
                same = png(os.path.join(V, sub, f)) == png(os.path.join(t32, f))
            else:
                same = strip(os.path.join(V, sub, f)) == strip(os.path.join(t32, f))
            print(("same     " if same else "DIFFERS  ") + "campaign_v32/" + sub + "/" + f)
            bad += not same
print("all tables reproduced" if not bad else f"{bad} table(s) differ")
sys.exit(1 if bad else 0)

"""Check that the files of SNAPSHOT.json are unchanged (their SHA-256 matches).

The modules in macroitems/ and the tests listed in SNAPSHOT.json are a frozen,
verbatim snapshot of the development repository at the recorded commit; they
must not be edited here.  Exit status 1 if any file differs or is missing.

    python tools/verify_snapshot.py
"""
import hashlib
import json
import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
snap = json.load(open(os.path.join(root, "SNAPSHOT.json")))
bad = 0
for f, h in sorted(snap["files"].items()):
    p = os.path.join(root, f)
    if not os.path.exists(p):
        print("MISSING ", f)
        bad += 1
    elif hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
        print("CHANGED ", f)
        bad += 1
print(f"{len(snap['files'])} files of the snapshot {snap['source_commit'][:12]} "
      f"(version {snap['source_version']}): " + ("unchanged" if not bad else f"{bad} differ"))
sys.exit(1 if bad else 0)

#!/bin/bash
# Gets the instances of the experiments into instances_raw/ and checks every file against the
# checksums in tools/.  The instances are not ours; see docs/reproducing.md#instances.
#
#   ./get_instances.sh                    download both collections and check every file
#   ./get_instances.sh --verify           check, without downloading, both collections already in
#                                         instances_raw/ (and pckp_benchmark_runs/ if present)
#   ./get_instances.sh --verify minelib   check only instances_raw/minelib/
#   ./get_instances.sh --verify pckp      check only the PCKP benchmark files
#
# Needs bash, curl, unzip, sha256sum (or shasum, on macOS) and Python 3.10+ ($PYTHON, default
# python, else python3).
#
# PCKP benchmark (Boland, Bley, Fricke, Froyland, Sotirov 2012): downloaded from its official
# record at the University of Newcastle (all rights reserved by the authors, so not
# redistributed here); the .lp.dat files read by the experiments are written from the official
# .lp files by tools/pckp_dat_from_lp.py.  On A-J they are the files read by our runs; on K-W
# the items are numbered as in the .lp file, and tools/pckp_run_numbering.py also writes
# instances_raw/pckp_benchmark_runs/ with the numbering of our runs (byte for byte our input).
# MineLib (Espinoza, Goycoolea, Moreno, Newman 2013; CC BY-SA 3.0): the ten instances, unmodified,
# from the archive attached to release v1.0.0 of this repository.  They can also be taken from
# https://mansci-web.uai.cl/minelib/: put the .blocks, .prec, .upit and .cpit files in
# instances_raw/minelib/ and run ./get_instances.sh --verify minelib.
set -euo pipefail
cd "$(dirname "$0")"          # portable: no readlink -f (absent on older macOS)
PYTHON=${PYTHON:-$(command -v python || command -v python3)}
command -v sha256sum >/dev/null 2>&1 || sha256sum() { shasum -a 256 "$@"; }   # macOS

verify() {   # [all|minelib|pckp]
  lists=""
  case "${1:-all}" in all|minelib) lists="tools/minelib_sha256.txt";; pckp) ;;
    *) echo "usage: $0 [--verify [minelib|pckp]]" >&2; exit 2;; esac
  case "${1:-all}" in all|pckp)
    lists="$lists tools/pckp_sha256.txt"
    [ -d instances_raw/pckp_benchmark_runs ] && lists="$lists tools/pckp_run_sha256.txt";; esac
  (cd instances_raw && for l in $lists; do cat "../$l"; done | grep -v '^#' | sha256sum -c --quiet -)
  echo "instances verified: $(cat $lists | grep -vc '^#') files"
}
if [ "${1:-}" = "--verify" ]; then verify "${2:-all}"; exit 0; fi

fetch() {   # url sha256 file
  [ -f "$3" ] || curl -L --fail -o "$3" "$1"
  echo "$2  $3" | sha256sum -c -
}
mkdir -p downloads
fetch https://ndownloader.figshare.com/files/54409565 \
      9b94504962dd01b35e5ffb5f51c29ccb4d2d505713c8f384838186b90364cb43 downloads/pckp_newcastle.zip
fetch https://github.com/fabiofurini/pckp-optimal-faces/releases/download/v1.0.0/minelib.zip \
      c241992dc153e75b0e27fc3a8be04edf6854f83a31542d8bdd1478e704692c6b downloads/minelib.zip

rm -rf instances_raw && mkdir -p instances_raw/pckp_benchmark
unzip -q downloads/minelib.zip -d instances_raw
tmp=$(mktemp -d)
unzip -q downloads/pckp_newcastle.zip 'LPS/telecom/*.lp' 'LPS/mining/*.lp' 'LPS/results.txt' -d "$tmp"
mv "$tmp/LPS/telecom" "$tmp/LPS/mining" instances_raw/pckp_benchmark/
mv "$tmp/LPS/results.txt" instances_raw/pckp_benchmark/best_known_original.txt
rm -rf "$tmp"
"$PYTHON" tools/pckp_dat_from_lp.py instances_raw/pckp_benchmark/*/*.lp
cp tools/pckp_manifest.csv instances_raw/pckp_benchmark/MANIFEST.csv
"$PYTHON" tools/pckp_run_numbering.py
verify

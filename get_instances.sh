#!/bin/bash
# Gets the instances (not ours, unmodified; see ATTRIBUTION.txt inside the archive) and
# unpacks them into instances_raw/.
#
#   ./get_instances.sh            the archive of release v1.0.0 of this repository, checksummed
#   ./get_instances.sh --verify   only check instances_raw/minelib against tools/minelib_sha256.txt
#
# The MineLib files can also be downloaded from their original source,
# https://mansci-web.uai.cl/minelib/ (Espinoza, Goycoolea, Moreno, Newman 2013): put the
# .blocks, .prec, .upit and .cpit files of the ten instances in instances_raw/minelib/ and run
# ./get_instances.sh --verify, which checks that they are the files used in the experiments.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [ "${1:-}" = "--verify" ]; then
  (cd instances_raw && grep -v '^#' ../tools/minelib_sha256.txt | sha256sum -c --quiet -) && echo "MineLib files verified"
  exit 0
fi
URL=https://github.com/fabiofurini/pckp-optimal-faces/releases/download/v1.0.0/instances.zip
SHA=597df4b409b780502a181a3b84e846dba37aabc1e878625f0f5f29a32c0926a4
[ -f instances.zip ] || curl -L --fail -o instances.zip "$URL"
echo "$SHA  instances.zip" | sha256sum -c -
rm -rf instances_raw && mkdir instances_raw && unzip -q instances.zip -d instances_raw
(cd instances_raw && grep -v '^#' ../tools/minelib_sha256.txt | sha256sum -c --quiet -)
echo "instances in instances_raw/: $(ls instances_raw)"

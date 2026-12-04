#!/bin/bash
# Downloads the benchmark instances (not ours, unmodified; see ATTRIBUTION.txt
# inside the archive) from the release of this repository, checks them, and
# unpacks them into instances_raw/.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
URL=https://github.com/fabiofurini/pckp-optimal-faces/releases/download/v1.0.0/instances.zip
SHA=597df4b409b780502a181a3b84e846dba37aabc1e878625f0f5f29a32c0926a4
[ -f instances.zip ] || curl -L --fail -o instances.zip "$URL"
echo "$SHA  instances.zip" | sha256sum -c -
rm -rf instances_raw && mkdir instances_raw && unzip -q instances.zip -d instances_raw
echo "instances in instances_raw/: $(ls instances_raw)"

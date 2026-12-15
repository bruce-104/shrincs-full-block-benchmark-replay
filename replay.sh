#!/usr/bin/env bash
# Run from a clean extraction. Once dependencies are staged, no network, wallet or node is required.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
sha256sum --quiet -c SHA256SUMS
what=${1:-analysis}
test "$what" = analysis || test "$what" = checks || test "$what" = measure
if [ "$what" = analysis ]; then
    mkdir -p work/recomputed
    python3 -B source/analyze.py raw work/recomputed
    for f in summary paired strata breakdown; do cmp "raw/$f.csv" "work/recomputed/$f.csv"; done
    echo 'All four recorded tables reproduced.'
    exit 0
fi
if ! sha256sum -c INPUT-SHA256SUMS; then
    echo "Stage the three exact inputs listed in INPUTS.md, then use a clean extraction." >&2
    exit 2
fi
mkdir -p work
if test -e work/core; then echo 'Use a fresh extraction.' >&2; exit 2; fi
mkdir -p work/core work/v11 work/all
tar -xzf input/core.tgz -C work/core --strip-components=1 --no-same-owner
python3 -B -m zipfile -e input/v11.zip work/v11
dpkg-deb -x input/boost.deb work/local
(cd work/v11/shrincs-native; sha256sum --quiet -c SHA256SUMS; bash build.sh benchmark)
cp fixtures/*.bin work/all/
cp raw/blocks.json work/all/
python3 -B source/check_wire.py --rebuild --reference
bash source/config.sh
ninja -C work/build -j "${JOBS:-4}" bitcoinkernel
python3 -B source/build_driver.py
python3 -B source/build_driver.py profile
if nm -D work/block | grep -E 'secp256k1|shrincs';then echo 'Unexpected symbol export.' >&2; exit 3;fi
mkdir work/fresh
cp raw/blocks.json work/fresh/
python3 -B source/trials.py checks work/fresh
if test "$what" = measure; then
    python3 -B source/trials.py run work/fresh
    python3 -B source/trials.py profile work/fresh
    python3 -B source/analyze.py work/fresh work/fresh
fi

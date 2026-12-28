#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
sha256sum --quiet -c pins105.txt
for d in end105 raw105/freeze-183 raw105/obs raw105/verification-183; do
 (cd "$d" && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
check() {
 expected=$1
 shift
 python -B "$@" >"$tmp/out"
 cmp "$tmp/out" "$expected"
}
check ind105.json end105/independent.py
check depth105.json end105/depth.py
check results105.json end105/review.py
if [ "$#" = 0 ]; then
 echo "Limited audit. Private archive not supplied."
 exit 0
fi
check coverage105.json end105/coverage.py "$1"
check grid105.txt raw105/obs/archive_grid.py "$1"
check reproduction105.json raw105/verification-183/run_private.py "$1" raw105/src
echo "Private rerun matched. LOCKED."

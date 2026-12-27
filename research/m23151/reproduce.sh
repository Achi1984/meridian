#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m20:$PWD/../m20next:$PWD/../m2061:$PWD/../m22151:$PWD/../m23:$PWD/../m2351:$PWD/../m23101:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python ../m23/venue.py "$DATA" "$INPUT" "$OUT"
python ../m22151/algo151.py "$DATA" "$INPUT" "$OUT/algo_rows.csv" > "$OUT/algo.csv"
python ../m2351/events51.py "$DATA" "$INPUT" "$OUT"
python verify151.py "$DATA" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

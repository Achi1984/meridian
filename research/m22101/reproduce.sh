#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m2251:$PWD/../m20121:$PWD/../m20next:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
(cd "$OUT" && python "$OLD/carry220.py" "$DATA")
python replay131.py "$DATA" "$PREV" "$OUT"
python verify141.py "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

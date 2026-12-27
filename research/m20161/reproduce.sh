#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:../m2081:../m20101:../m20121:../m20141:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python rotation161.py "$DATA" "$PREV" "$BTC" "$OUT"
python capital171.py "$DATA" "$INPUT" > "$OUT/capital171.csv"
python verify161.py "$DATA" "$PREV" "$BTC" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

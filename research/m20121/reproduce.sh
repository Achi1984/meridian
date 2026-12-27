#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:../m2081:../m20101:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python first121.py "$DATA" "$FIXED" "$OUT"
python study.py "$DATA" "$INPUT" "$BTC" "$OUT"
python verify131.py "$DATA" "$INPUT" "$OUT"
python short136.py "$DATA" "$PREV" > "$OUT/short136.csv"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

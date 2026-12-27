#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:../m2081:../m20101:../m20121:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python entry141.py "$DATA" "$INPUT" "$BTC" "$OUT"
python close141.py "$DATA" "$OUT/flags.csv"
python attribution146.py "$DATA" "$PREV" "$BTC" > "$OUT/attribution146.csv"
python verify141.py "$DATA" "$PREV" "$BTC" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:../m2081:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python annual.py "$ENTRIES" "$OUT"
python factors.py "$DATA" "$ENTRIES" > "$OUT/factors.csv"
python mfe.py "$DATA" "$FIXED" "$OUT"
python replay.py "$DATA" "$INPUT" "$BTC" "$OUT"
python impact.py "$OUT"
python years115.py "$OUT"
python verify.py "$DATA" "$INPUT" "$BTC" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

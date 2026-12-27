#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python trades81.py "$DATA" "$FIXED" "$OUT"
python bridge.py "$FIXED" "$OUT"
python venue.py "$DATA" "$INPUT" > "$OUT/venue.csv"
python features91.py "$DATA" "$OUT/entries.csv" "$OUT"
python shadow.py "$OUT/features.csv" "$OUT/shadow.csv"
python context94.py "$DATA" "$FIXED" "$PRICES" > "$OUT/context94.csv"
python gate96.py "$DATA" "$INPUT" "$OUT"
python verify.py "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

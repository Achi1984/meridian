#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m21:$PWD/../m2151:$PWD/../m21101:$PWD/../m21151"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python ../m2151/core81.py "$DATA" "$OUT"
python ../m21101/exposure.py "$DATA" "$OUT"
python plans22.py "$DATA" "$OUT"
python rank22.py > "$OUT/history.csv"
python verify22.py "$DATA" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

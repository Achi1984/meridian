#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m21:$PWD/../m2151"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python ../m2151/core81.py "$DATA" "$OUT"
python exposure.py "$DATA" "$OUT"
python timing.py "$DATA" "$OUT"
python verify.py "$DATA" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

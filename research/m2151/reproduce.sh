#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m21"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python trend51.py "$DATA" "$OUT"
python core81.py "$DATA" "$OUT"
python portfolio71.py "$DATA" "$OUT"
python diagnose.py "$OUT"
python verify.py "$DATA" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

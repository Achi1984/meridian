#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m20:$PWD/../m20next:$PWD/../m2061:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python algo151.py "$DATA" "$INPUT" "$OUT/algo_rows.csv" > "$OUT/algo.csv"
python verify191.py "$DATA" "$INPUT" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

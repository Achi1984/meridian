#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/../m20:$PWD/../m20next:$PWD/../m2061:$PWD/../m22151:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
python -m unittest discover
python venue.py "$DATA" "$INPUT" "$OUT"
python paths23.py "$DATA" "$INPUT" "$OUT"
python verify23.py "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

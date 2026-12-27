#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="../m20:../m20next:../m2061:../m2081:../m20101:../m20121:../m20141:../m20161:${OLD:?}"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
OLD_SUMS="$PWD/okx.sha256"
(cd "$DATA" && sha256sum -c "$OLD_SUMS")
python -m unittest discover
python study181.py "$DATA" "$INPUT" "$OUT"
python maker191.py "$DATA" "$PREV" "$BTC" "$OUT"
python verify181.py "$DATA" "$OUT"
for csv in *.csv; do diff -u "$csv" "$OUT/$csv"; done
echo "All tables reproduced."

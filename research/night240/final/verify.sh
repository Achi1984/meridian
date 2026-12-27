#!/bin/bash
# Run in a checkout with M19_CACHE, M18_LIQ and RE_REF set to absolute local paths.
set -euo pipefail
cd "$(dirname "$0")"
: "${M19_CACHE:?}" "${M18_LIQ:?}" "${RE_REF:?}"
export M19_DIR="$(cd ../../../scripts/m19100 && pwd)"
export PYTHONPATH="$M19_DIR:$PWD/../f:$PWD/../../m19240_claude:${PYTHONPATH:-}"
export PYTHONDONTWRITEBYTECODE=1
check_time() { python -c "from history import guard; guard()"; }
check_time
python -m unittest -q test_final
python -m unittest -q test_losses215 test_carry220 test_cascade225 test_execution230 ref240
check_time
(cd "$RE_REF"; python -m unittest -q test_signals test_study; python compare.py)
check_time
(cd ../d; python -m unittest -q test_replay)
(cd ../e; python -m unittest -q test_portfolio)
(cd ../f; python check235.py "$M19_DIR" ../e/portfolio235.csv; python -m unittest -q test_control240 test_check235 test_cross240 test_sample240)
check_time
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
base=$PWD
cd "$out"
python "$base/../e/portfolio.py" "$M19_DIR"
cmp portfolio235.csv "$base/../e/portfolio235.csv"
python "$base/../d/replay.py" "$RE_REF" "$M19_CACHE/m19205" "$M19_CACHE/m193/cache"
cmp re40.csv "$base/../d/re40.csv"
check_time
python "$M19_DIR/carry220.py" "$M19_CACHE"
cmp carry220.csv "$M19_DIR/carry220.csv"
python -c 'from pathlib import Path; import sys,cascade225; cascade225.run(Path(sys.argv[1]))' "$M19_CACHE"
cmp cascadetrades225.csv "$M19_DIR/cascadetrades225.csv"
check_time
python "$base/audit_final.py" carrytrades220.csv
cmp comparison.csv "$base/comparison.csv"
cmp risk.csv "$base/risk.csv"
echo "Six CSV comparisons passed"

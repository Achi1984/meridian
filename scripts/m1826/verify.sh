set -eu
check_date() { test "$(TZ=Europe/Vienna date +%Y)" -lt 2027; }
check_date
src=../../audited25
for f in metadata series flags delayflags;do check_date;ln -sf "$src/$f" "$f";done
check_date
"$src"/rundelay > accounts.csv
check_date
OMP_NUM_THREADS=7 "$src"/runrandom 10000
for f in accounts.csv paths.csv ledger.csv stress.csv tape.csv; do check_date;cmp "$f" "$src/$f";done
check_date
(cd "$src";OPENBLAS_NUM_THREADS=2 python inference.py --check)

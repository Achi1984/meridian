set -eu
[ "$(TZ=Europe/Vienna date +%Y)" -lt 2027 ] || exit 1
export OPENBLAS_NUM_THREADS=2
python phase.py
g++ -std=c++17 -O3 ../m18/account.cpp -o runaccount
for h in 1 4 12 24 72; do
 (cd "$h"; ../runaccount > account.csv)
done

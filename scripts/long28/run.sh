set -eu
guard_vienna() { test "$(TZ=Europe/Vienna date +%Y)" -lt 2027; }
for file in series flags; do guard_vienna; ln -sf "../audited25/$file" "$file"; done
guard_vienna
python long.py --quick
guard_vienna
python long.py
guard_vienna
g++ -O3 -ffp-contract=off delayed.cpp -o rundelay
guard_vienna
./rundelay >accounts.csv
guard_vienna
g++ -O3 -march=native -ffp-contract=off -fopenmp random.cpp -o runrandom
guard_vienna
OMP_NUM_THREADS=5 ./runrandom 10000
guard_vienna
python verify.py

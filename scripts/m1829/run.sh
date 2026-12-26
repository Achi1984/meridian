set -eu
guard_vienna() { test "$(TZ=Europe/Vienna date +%Y)" -lt 2027; }
for f in metadata series flags delayflags;do guard_vienna;ln -sf ../audited25/$f .;done
guard_vienna
python make29.py
guard_vienna
g++ -O3 -march=native -ffp-contract=off -fopenmp random.cpp -o runrandom
guard_vienna
g++ -O3 -ffp-contract=off delayed.cpp -o rundelay
guard_vienna
./rundelay > accounts.csv
guard_vienna
OMP_NUM_THREADS=7 ./runrandom 10000

set -eu
test "$(TZ=Europe/Vienna date +%Y)" -lt 2027
python build.py
g++ -O3 -march=native -ffp-contract=off -fopenmp random.cpp -o runrandom
g++ -O3 -ffp-contract=off delayed.cpp -o rundelay
./rundelay > accounts.csv
OMP_NUM_THREADS=7 ./runrandom 10000
python randomstats.py > stats.log
python study.py
python quality.py
OPENBLAS_NUM_THREADS=2 python inference.py

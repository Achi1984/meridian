"""Optional comparison with Claude reference from #3556."""
import csv
from random import Random
from math import isclose
import kelly_ref
from wallet import weight, events, replay, CASES

def compare(values):
    assert isclose(weight(values),kelly_ref.weight(values),abs_tol=1e-12,rel_tol=0)

rng=Random(3555)
for _ in range(1000):
    compare([rng.uniform(-1,1.05) for _ in range(rng.randint(0,100))])
with open('../btc71-80/legs.csv') as f:
    data=events(csv.DictReader(f))
print('1000 artificial cases passed')
from math import fsum
count=0
for case in CASES:
    for group in ('all','strong','lag'):
        path=[]
        for day,side,grid in data:
            moves=[v[1] for v in grid[case].values() if group=='all' or v[0]==group]
            if day.year==2026:
                compare(path)
                count+=1
            path.append(fsum(moves)/len(moves))
print(count,'historical weights verified')

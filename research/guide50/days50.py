"""Exploratory paired day bootstrap. All entries on one UTC day stay together."""
from collections import defaultdict
import csv
from random import Random
from statistics import mean, median

days=defaultdict(list)
with open('windows.csv') as f:
    for r in csv.DictReader(f):
        if r['cluster']==r['fall']=='1' and int(r['n']):
            days[r['day']].append((float(r['lag11']),float(r['all11'])))
rng=Random(3611)
pairs=[(len(v),sum(x for x,y in v),sum(x-y for x,y in v)) for v in days.values()]
print('days',len(days),'win',sum(x>0 for _,x,_ in pairs),'equal',mean(x/n for n,x,_ in pairs))
for label,i in [('net',1),('vs_all',2)]:
    def pooled(a):
        return sum(r[i] for r in a)/sum(r[0] for r in a)
    values=sorted(pooled(rng.choices(pairs,k=len(pairs))) for _ in range(10000))
    print(label,pooled(pairs),values[249],values[9749])

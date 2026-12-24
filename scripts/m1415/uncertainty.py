"""Exploratory circular block bootstrap. Resample all coins jointly."""
import random
from datetime import date,timedelta
from study import scan,Path


def bootstrap(data,key,ref=None):
    monday=date(2024,12,30)
    weeks=[0.0]*(((date(2026,11,30)-monday).days//7)+1)
    for x in data:
        i=(date.fromisoformat(x['entry'][:10])-monday).days//7
        weeks[i]+=x[key]-(x[ref] if ref else 0)
    rng=random.Random(2411)
    draws=[]
    for _ in range(10000):
        sample=[]
        while len(sample)<len(weeks):
            start=rng.randrange(len(weeks))
            sample.extend(weeks[(start+j)%len(weeks)] for j in range(4))
        draws.append(sum(sample[:len(weeks)]))
    draws.sort()
    return len(weeks),sum(x>0 for x in weeks),round(draws[249],2),round(draws[9749],2)


if __name__=='__main__':
    import sys
    data=list(scan(Path(sys.argv[1])))
    for k,r in [('filtered_dynamic',None),('filter','fixed'),('filtered_dynamic','filter')]:
        print(k,r,bootstrap(data,k,r))

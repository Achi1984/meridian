"""Exploratory paired bootstrap. Months, not trades, are resampled together."""
from datetime import datetime, timedelta
from pathlib import Path
from math import prod
from random import Random
import csv,json


def estimate():
    pairs=json.loads(Path('pairs.json').read_text())
    rows=[['symbol','observed_months','active_months','limit_minus_active','p025','p975']]
    for symbol in ['SOL','ALGO']:
        days={(y,m):[1.,1.] for y in range(2022,2027) for m in range(1,13)
              if (y,m)<(2026,12) and not (symbol=='ALGO' and (y,m)==(2024,8))}
        for s,j,_,_,_,active,_,_,limit in pairs:
            if s!=symbol:
                continue
            t=datetime(2021,12,30)+timedelta(minutes=15*j)
            month=days[t.year,t.month]
            month[0]*=1+active
            month[1]*=1+(limit or 0)
        blocks=list(days.values())
        def delta(b):
            return 150*(prod(v for _,v in b)-prod(v for v,_ in b))
        rng=Random(3760)
        samples=sorted(delta(rng.choices(blocks,k=len(blocks))) for _ in range(10000))
        rows.append([symbol,len(days),sum(x!=1 for x,_ in blocks),round(delta(blocks),4),
                     round(samples[249],4),round(samples[9749],4)])
    return rows


if __name__=='__main__':
    with open('uncertainty.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(estimate())

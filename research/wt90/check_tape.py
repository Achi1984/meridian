"""Recompute account balances, drawdowns and stress from the exported ledger."""
import json,csv
from math import fsum,isclose,prod
from pathlib import Path
from collections import defaultdict


def check():
    tape=json.loads(Path('replay.json').read_text())
    with open('results.csv') as file:
        totals={x['arm']:x for x in csv.DictReader(file) if x['period']=='all'}
    for arm,records in tape.items():
        days=defaultdict(list)
        cash=peak=150
        stressed=150
        worst=wins=0
        for s,j,i,d,p,q,carry,r,stress,state,reason in records:
            assert i>=j>=192 and d in (-1,1)
            funding=fsum(x*y for x,y in carry)
            units=cash*.01/(.015*p)
            pnl=units*(d*(q-p-funding)-.0007*(p+q))
            wins+=pnl>0
            assert isclose(pnl/cash,r,abs_tol=1e-12)
            days[j//96].append(1+pnl/cash)
            cash+=pnl
            peak=max(peak,cash)
            worst=max(worst,100*(1-cash/peak))
            stressed+=stressed*.01/(.015*p)*(d*(q-p-funding)-.0014*(p+q))
        daily=sorted(prod(v) for v in days.values())
        for key,x in [('balance',cash),('dd',worst),('stress',stressed),('trades',len(records)),
                      ('wins',wins),('minus3',150*prod(daily[:-3]))]:
            assert abs(float(totals[arm][key])-x)<.000051,(arm,key,x)
        print(arm,'days',len(daily),'best3',daily[-3:])


if __name__=='__main__':
    check()

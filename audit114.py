"""Re-run the risk-limit cases and record final observed exits including halt dates."""
from report114 import *
from cause114 import iso
from math import fsum
import csv

def run(folder,out):
    meta,data,signals=load(folder)
    p,_=panels(data,meta)
    corr=correlations(data)
    details=[]
    for group,periods in p.items():
        subset=select(signals,periods)
        for side in ('long','short'):
            for method in ('maker','taker','queue'):
                for label,start,end in [('24m',FIRST,LAST),('first',FIRST,MID),('last',MID,LAST)]:
                    ledger=[]
                    r=simulate(data,subset,corr,start,end,method,side,'wall',ledger=ledger)
                    last=max((x['exit_i'] for x in ledger),default=None)
                    details.append(dict(group=group,side=side,method=method,window=label,
                        net=r['net'],fills=r['fills'],daily=r['daily_halts'],halted=r['halted'],
                        last_utc=iso(last) if last is not None else ''))
        print(group,flush=True)
        write(out/'halts.csv',details)

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))

"""Exploratory checks only. Do not select trading days from these results."""
import csv
from datetime import date
from statistics import mean
from study import load,account,write


def run():
    days=load()
    with open('flags.csv') as f:
        flags=list(csv.DictReader(f))
    factors,weekdays=[],[]
    for block in ('early','late'):
        for feature in ('oi','negative','volume','illiquid','accel','veto'):
            for state in ('True','False'):
                sub=[r for r in flags if r['known']=='True' and r['block']==block and r[feature]==state]
                factors.append(dict(block=block,feature=feature,flag=state,n=len(sub),mean_bp=10000*mean(float(r['net_unit']) for r in sub),
                                    spike_pct=100*mean(r['spike']=='True' for r in sub)))
        for weekday in range(7):
            sub=[d for d in days if d[1]==block and date.fromisoformat(d[0]).weekday()==weekday]
            for filtered,k in ((False,1),(True,3)):
                full,_=account(sub,k,filtered,'base',.001)
                _,log=account(sub,k,filtered,'base',.002)
                drop=[t['day'] for t in sorted(log,key=lambda t:-t['net'])[:5]]
                stress,_=account(sub,k,filtered,'base',.002,drop)
                weekdays.append(dict(block=block,weekday=weekday,k=k,filtered=filtered,**full,stress=stress['net']))
    write('factors',factors)
    write('weekdays',weekdays)


if __name__=='__main__':
    run()

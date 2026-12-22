"""Cross-check annual simulations against the unchanged V12.96 paper engine."""
import csv
from pathlib import Path
import sys
from engine96 import advance,seed
from panel102 import CORE,START,BAR
from report102 import FIRST,JUNE,LAST,load


def reconcile(folder,report):
    _,p=load(folder)
    data=p[0]
    bars={c:data[c]['bars'] for c in CORE}
    # BTC is the time index only for fixed and corr. Neither reads BTC prices.
    bars['BTC']=bars['ALGO']
    rates={c:data[c]['rates'] for c in CORE}
    missing={c:data[c]['gaps'] for c in CORE}
    with report.open() as f:
        rows=list(csv.DictReader(f))
    for start,end,name in [(FIRST,LAST,'year'),(FIRST,JUNE,'first'),(JUNE,LAST,'second')]:
        for mode,threshold in [('fixed','off'),('corr','0.75')]:
            r=next(r for r in rows if r['window']==name and r['group']=='core'
                   and r['threshold']==threshold and r['execution']=='taker')
            s,_=advance(seed(START+start*BAR,mode,480),{c:v[:end] for c,v in bars.items()},rates,missing)
            for k,j in [('net','equity'),('stress','equity_stress'),('dd','max_dd'),('n','closed')]:
                if abs(float(r[k])-s[j]+(5000 if k in ('net','stress') else 0))>=.000006:
                    raise ValueError((name,mode,k))
            print(name,mode,s['closed'],s['equity'])


if __name__=='__main__':
    reconcile(Path(sys.argv[1]),Path(sys.argv[2]))

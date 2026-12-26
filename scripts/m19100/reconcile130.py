"""Reconcile constant exposures independently with previous portfolio and filter models."""
from pathlib import Path
import sys
import csv
from portfolio120 import simulate as previous
from switch130 import inputs,PERIODS,simulate,MODES
from weeks import summarize


def run(root):
    longs,shorts,labels=inputs(root)
    with Path(__file__).with_name('switch130.csv').open() as f:
        scores={(r['period'],r['bp'],r['mode']):r for r in csv.DictReader(f)}
    checked=0
    for period,start,end in PERIODS:
        for bp in (7,14):
            left,right=([r for r in rows if start<=r[0]<end] for rows in (longs,shorts))
            for mode in MODES:
                trades,audit=simulate(left,right,labels,bp,mode)
                for e in audit:
                    live=[r for r in audit if r['entry']<=e['entry']<r['exit']]
                    if len(live)!=len({r['side'] for r in live}) or (mode=='switch' and len(live)>1):
                        raise ValueError('occupancy')
                    if sum(r['notional'] for r in live)*(1+bp/10000)>min(1000,e['equity'])+1e-7:
                        raise ValueError('exposure')
                if mode in ('dynamic','switch'):
                    continue
                free=0
                selected=[]
                for r in left:
                    if ('recovery' not in mode or r[5]) and r[0]>=free:
                        selected.append(r[:5])
                        free=r[1]
                data={'ALGO':selected}
                if mode.startswith('equal'):
                    data['Short']=right
                old=previous(data,bp,start)[0]
                result=summarize(old,set())
                row=scores[period,str(bp),mode]
                if (len(trades)!=len(old) or
                    any(t!=u or abs(v-w)>1e-7 for (t,v),(u,w) in zip(trades,old)) or
                    abs(float(row['net'])-result['total'])>1e-6):
                    raise ValueError((period,bp,mode))
                checked+=1
    print(checked,'constant ledgers matched, all 60 exposure paths verified')


if __name__=='__main__':
    run(Path(sys.argv[1]))

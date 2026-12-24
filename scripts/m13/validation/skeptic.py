"""Read-only checks on the frozen journals. Run with Python 3.12 and NumPy."""
import csv,math
from datetime import date,timedelta
from pathlib import Path
from statistics import stdev
import numpy as np
ROOT=Path(__file__).resolve().parent
def read(path):
    with path.open() as f: return list(csv.DictReader(f))

def weeks(rows):
    x=[0.]*262
    seen=set()
    for r in rows:
        day=date.fromisoformat(r['day'])
        if not date(2021,12,1)<=day<=date(2026,11,25): raise ValueError('date')
        net=float(r['net'])
        if not math.isfinite(net): raise ValueError('net')
        k=(day,r['coin'])
        if k in seen: raise ValueError('duplicate')
        seen.add(k)
        x[(day-date(2021,11,29)).days//7]+=net
    return x

def metrics(x):
    pos=sorted((z for z in x if z>0),reverse=True)
    total=sum(x)
    return dict(net=total,ex5=total-sum(pos[:5]),share=sum(pos[:5])/sum(pos) if pos else None,
                t=total/(len(x)**.5*stdev(x)) if stdev(x) else None)

def scaled(rows):
    return [dict(r,net=float(r['net'])*min(1,2.5/float(r['planned']))) for r in rows]

def check():
    if not __debug__: raise RuntimeError('Assertions required')
    trials=read(ROOT.parent/'neighbors/trials.csv')
    for block in ('full','early','late'):
        for bp in (10,20):
            rows=read(ROOT/f'{block}{bp}.csv')
            ref=next(r for r in trials if r['name']=='joint' and r['block']==block and int(r['bp'])==bp)
            assert len(rows)==int(ref['n'])
            for k,v in metrics(weeks(rows)).items():
                if k in ('net','ex5'): assert abs(v-float(ref[k]))<1e-5
            for r in rows:
                d=date.fromisoformat(r['day'])
                assert 0<int(r['minutes'])<=7200 and 0<float(r['amount'])<=100
                assert float(r['planned'])>0 and int(r['side']) in (-1,1)
                if block=='early': assert d+timedelta(days=5)<date(2024,1,1)
                if block=='late': assert d>=date(2024,1,1)
    orig=read(ROOT.parent/'neighbors/ledger_joint.csv')
    new=read(ROOT/'full10.csv')
    assert len(orig)==len(new)
    for r,t in zip(orig,new):
        for k in r:
            if k!='oi_pct': assert r[k]==t[k],k
    return True
if __name__=='__main__': print('Journals reconciled:',check())

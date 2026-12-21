"""Sensitivity checks after the six-group comparison, run with same PYTHONPATH as report114."""
from report114 import *
from sim114 import prepare
from cause114 import iso,write
from collections import defaultdict
from hashlib import sha256
from math import fsum


def focus(folder,out):
    meta=json.loads((folder/'manifest.json').read_text())
    periods,_=panels({},meta)
    cap=json.loads((ROOT/'cap50.json').read_text())
    data={}
    signals=defaultdict(list)
    p=[]
    for i,j,_ in periods['young']:
        t=START+i*BAR
        coins=groups(cap[str(t)]['members'],[],t)['young']
        p.append((i,j,coins))
        for c in sorted(coins.intersection(meta['markets']).difference(data)):
            raw=(folder/(c+'.json')).read_bytes()
            assert sha256(raw).hexdigest()==meta['markets'][c]['sha256']
            data[c]=prepare(c,json.loads(raw),signals)
    for x in signals.values(): x.sort()
    subset=select(signals,p)
    corr=correlations(data)
    rows=[]
    for risk in ('fixed','adaptive'):
        ledger=[]
        r=simulate(data,subset,corr,FIRST,LAST,'maker','short',risk,ledger)
        bycoin=defaultdict(list)
        for t in ledger:
            bycoin[t['coin']].append(t['net'])
        ranked=sorted(bycoin,key=lambda c:-fsum(bycoin[c]))
        print(risk,r['net'],len(ledger),len(bycoin),iso(ledger[0]['entry_i']),iso(ledger[-1]['exit_i']))
        print([(c,round(fsum(bycoin[c]))) for c in ranked])
        for drop in [[]]+[[c] for c in ranked]+[ranked[:3]]:
            candidates={i:[s for s in x if s[1] not in drop] for i,x in subset.items()}
            a=simulate(data,candidates,corr,FIRST,LAST,'maker','short',risk)
            rows.append(dict(risk=risk,removed='+'.join(drop) or 'none',net=a['net'],stress=a['stress'],
                             dd=a['dd'],fills=a['fills'],original_contribution=fsum(fsum(bycoin[c]) for c in drop)))
    write(out/'focus.csv',rows)

if __name__=='__main__':
    focus(Path(sys.argv[1]),Path(sys.argv[2]))

"""Post-hoc accounting identity. Keep replacement trades separate from size changes."""
from study import read_features,write
from pathlib import Path
import csv,sys
from datetime import date
from collections import defaultdict

def run(root):
    features=read_features(root)
    groups=defaultdict(dict)
    with open('entries.csv') as f:
        for t in csv.DictReader(f):
            groups[t['mode']][t['coin'],date.fromisoformat(t['day'])]=float(t['net'])
    base=groups['base']
    rows=[]
    for mode in ('depth','guard','both'):
        new=groups[mode]
        delta=defaultdict(list)
        for k in sorted(base.keys()|new.keys()):
            oi,f=features[k]
            if k not in base: reason='new'
            elif k in new: reason='resized'
            elif mode!='depth' and (oi is None or f is None): reason='missing'
            elif mode!='depth' and oi>0 and f<0: reason='squeeze'
            else: reason='displaced'
            delta[reason].append(new.get(k,0)-base.get(k,0))
        assert abs(sum(map(sum,delta.values()))-sum(new.values())+sum(base.values()))<1e-6
        for reason,v in sorted(delta.items()):
            rows.append(dict(mode=mode,reason=reason,n=len(v),delta=sum(v)))
    write('attribution.csv',rows)

if __name__=='__main__': run(Path(sys.argv[1]))

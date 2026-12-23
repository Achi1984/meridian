"""Exploratory paired exits on identical accepted entries. No reallocation."""
from pathlib import Path
import csv,sys,hashlib
from collections import defaultdict
from portfolio import write

def run(root):
    path=root/'dyn'/'ledger.csv'
    manifest=Path('../risk/files.sha256').read_text()
    assert hashlib.sha256(path.read_bytes()).hexdigest()+'  dyn/ledger.csv' in manifest
    with path.open() as f:
        control={(r['coin'],r['day']):float(r['net'])/100 for r in csv.DictReader(f) if r['rule']=='vol'}
    out=[]
    for mode in ('S','MS','P','MP'):
        groups=defaultdict(list)
        with open('ledger_'+mode+'.csv') as f:
            for t in csv.DictReader(f):
                if t['reason']!='squeeze' and not t['partial']: continue
                actual=float(t['net'])
                hold=control[t['coin'],t['day']]*float(t['amount'])
                oi=t['prior_oi_pct']
                label='missing' if not oi else 'rising' if float(oi)>0 else 'other'
                for group in ('all',label):
                    groups[group].append((actual,hold))
        for group,v in sorted(groups.items()):
            out.append(dict(mode=mode,prior_oi=group,n=len(v),helped=sum(a>b for a,b in v),
                            actual=sum(a for a,b in v),without=sum(b for a,b in v),
                            difference=sum(a-b for a,b in v)))
    write('attribution.csv',out)

if __name__=='__main__': run(Path(sys.argv[1]))

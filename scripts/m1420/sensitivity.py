"""Exploratory extension after the primary test. Same account simulation."""
from portfolio import run
from diagnose import events
from pathlib import Path
import sys,csv

if __name__=='__main__':
    root=Path(sys.argv[1])
    with open(sys.argv[2]) as f:
        oi={(c,int(t)):(a,b) for c,t,a,b in csv.reader(f)}
    data=list(events(root,oi))
    groups={name:{(x['coin'],x['t']) for x in data if fn(x)} for name,fn in [
        ('paired',lambda x:x['block'] is not None),
        ('veto',lambda x:x['block'] is False),
        ('regime',lambda x:x['regime'])]}
    results=run(root,groups)
    with open('sensitivity.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0],lineterminator='\n')
        w.writeheader()
        w.writerows(results)

"""Rebuild fees and funding of every archived exit using actual settlement timestamps."""
import csv,json,sys
from pathlib import Path

def check(root):
    opens={}
    for i in range(2):
        with (root/'stop'/f'cases{i}.csv').open() as f:
            for r in csv.DictReader(f):
                if not r['error']: opens[r['coin'],r['day']]=float(r['x'])
    rates={}
    for i in range(8):
        with (root/f'extra{i}.jsonl').open() as f:
            for c,d,_,_,_,payments in map(json.loads,f): rates[c,d]=payments
    n=parts=0
    for p in Path('.').glob('ledger_*.csv'):
        with p.open() as f:
            for r in csv.DictReader(f):
                k=r['coin'],r['day']
                q=float(r['amount'])/opens[k]
                t=int(r['minutes'])
                part=int(r['partial'] or t)
                carry=sum(q*rate*mark*(1 if 60*h<=part else .5)
                          for h,_,rate,mark in rates[k] if 0<60*h<=t)
                fee=.001*float(r['amount'])*(1+float(r['exit_ratio']))
                assert abs(carry-float(r['funding']))<1e-7
                assert abs(fee-float(r['fees']))<1e-7
                n+=1
                parts+=int(part<t)
    print(n,'checked including',parts,'partial exits')

if __name__=='__main__': check(Path(sys.argv[1]))

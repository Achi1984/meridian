"""Optional Claude reference audit. Run after study145.py."""
import csv
import json
from pathlib import Path
import sys
from history import guard,M
from ref145 import delta


def check(root):
    guard()
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    rows=list(csv.DictReader(Path('detail145.csv').read_text().splitlines()))
    if not rows:
        raise ValueError('empty audit')
    for r in rows:
        t=int(r['entry'])-5*M
        guard(t+720*M)
        prices={b['time']:b['open'] for b in json.loads((root/f'm195/paths/{t}.json').read_bytes())}
        e,l=int(r['early']),int(r['late'])
        f=[(s,p,rates[s]) for s,p in prices.items() if s in rates]
        ref=delta(int(r['qty']),(e,prices[e]),(l,prices[l]),f,int(r['bp']))
        if any(abs(actual-float(r[k]))>5.01e-7 for k,actual in zip(('price','fees','funding'),ref)):
            raise ValueError(r)
    print(len(rows),'rows reconciled')


if __name__=='__main__':
    check(Path(sys.argv[1]))

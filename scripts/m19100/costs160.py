"""Ex-post accounting only, hold quantities fixed at each modeled cost level."""
import json
from pathlib import Path
import sys
import math
import csv
from standalone160 import COINS,events,BEGIN,END,Q,START,write,guard
from profile160 import shape


def run(root):
    guard(END)
    controls={(r['coin'],r['rule'],int(r['bp'])):r for r in
              csv.DictReader(Path('standalone160.csv').read_text().splitlines()) if r['period']=='2024-26'}
    out=[]
    for coin in COINS:
        folder='m193' if coin in ('ALGO','ETH') else 'm195transfer'
        raw=json.loads((root/folder/f'{coin}.json').read_bytes())
        bars=raw['bars']
        rates={int(k):v for k,v in raw['rates'].items()}
        for rule,rows in events(bars,rates,shape).items():
            for bp in (7,14):
                free,cash,n=BEGIN,1000.,0
                price=funding=cost=0.
                for entry,end,sign,_ in rows:
                    if entry<free or end>=END:
                        continue
                    i=(entry-START)//Q
                    x,y=bars[i]['open'],bars[i+16]['open']
                    q=min(cash,1000)/(1+bp/10000)/x
                    move=q*sign*(y-x)
                    carry=-q*sign*math.fsum(b['open']*rates.get(b['time'],0) for b in bars[i+1:i+17])
                    fee=q*(x+y)*bp/10000
                    price+=move
                    funding+=carry
                    cost+=fee
                    cash+=move+carry-fee
                    free=end
                    n+=1
                ref=controls[coin,rule,bp]
                if int(ref['n'])!=n or abs(cash-1000-float(ref['net']))>1e-6:
                    raise ValueError('reconciliation')
                out.append(dict(coin=coin,rule=rule,bp=bp,n=n,price=price,funding=funding,
                                before_cost=price+funding,cost=cost,net=cash-1000))
    write('costs160.csv',out)


if __name__=='__main__':
    run(Path(sys.argv[1]))

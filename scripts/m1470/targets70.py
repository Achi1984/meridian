"""Freeze eligible signals prior to looking up OI. #2444."""
import sys,csv
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1465'))
from run65 import (read,MONTHS,LATE,load,EXTRA,extra,prior_bound,data,signals,permit,write)


def batches(roots,basket):
    history=defaultdict(list)
    coverage=[]
    decisions=[x for x in read('decisions') if x['basket']==basket]
    for m in MONTHS:
        if basket=='extra':
            if m not in LATE:
                continue
            start,btc,_,_=load(roots[1],'BTC',m)
            b,r,q={'BTC':btc},{},{}
            for c in EXTRA:
                try:
                    _,bars,rates,quotes=extra(roots[3],c,m)
                except (ValueError,FileNotFoundError) as err:
                    coverage.append(dict(month=m,coin=c,status=str(err)))
                    continue
                coverage.append(dict(month=m,coin=c,status='ok'))
                b[c],r[c],q[c]=bars,rates,quotes
            paused={s for s in range(5) if (prior_bound(history[s]) or 0)<0}
        else:
            start,b,r,q=data(roots,basket,m)
            d={int(x['score']):int(x['paused']) for x in decisions if x['month']==m}
            if set(d)!=set(range(5)):
                raise ValueError('decisions')
            paused={s for s in d if d[s]}
        events=signals(b,r,q,start,m,basket)
        orders={i:{c:x for c,x in batch.items() if permit('pause',x,paused)}
                for i,batch in events.items()}
        yield m,start,b,r,q,orders
        for batch in events.values():
            for x in batch.values():
                if not x['conflict']:
                    history[x['score']].append((x['week'],x['net']))

if __name__=='__main__':
    roots=list(map(Path,sys.argv[1:]))
    with open('targets.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        for basket in ('old','new','extra'):
            for *_,orders in batches(roots,basket):
                for batch in orders.values():
                    for c,x in batch.items():
                        out.writerow((c,x['t']))

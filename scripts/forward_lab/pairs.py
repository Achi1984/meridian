"""Six arms on shared decisions. No execution or model selection."""
from collections import defaultdict, Counter
from datetime import datetime, timezone
from math import fsum, isfinite
from statistics import median
from pathlib import Path
import hashlib
import json
import zipfile
import sys
from night import factory, BAR, DAY, IDEAS
from verify_pairs import verify, diagnoses

START=int(datetime(2026,12,21,6,15,tzinfo=timezone.utc).timestamp()*1000)
END=START+30*DAY
DIGEST='5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'
HERE=Path(__file__).parent


def validate(bars,first):
    for i,b in enumerate(bars):
        if b['time']!=first+i*BAR or not (0<b['low']<=min(b['open'],b['close'])
                <=max(b['open'],b['close'])<=b['high'] and b['volume']>0
                and all(isfinite(b[k]) for k in ('low','high','volume','open','close'))):
            raise ValueError('bad series')


def trade(bars,rates,i,idea,direction,delay,reverse):
    j=i+delay
    side=-direction if reverse else direction
    p=bars[j]['open']
    qty=1000/p
    held=bars[j:j+4]
    marks=[]
    trigger=None
    funding=0.
    for h in range(1,5):
        bar=bars[j+h]
        price=bar['open']
        funding+=side*qty*price*rates.get(bar['time'],0)
        cost=.0007*qty*(p+price)
        gross=side*qty*(price-p)
        marks.append(gross-funding-cost)
        if h<4 and trigger is None and side*(held[h-1]['close']-p)>=.005*p:
            trigger=marks[-1]
    swings=[side*qty*(b[k]-p) for b in held for k in ('low','high')]
    net=marks[-1]
    interim=max(marks[:-1])
    reason=('not_loss' if net>=0 else 'gave_back' if interim>0 else
            'costs' if gross-funding>=0 else 'intrabar_only' if max(swings)>0 else 'adverse')
    return dict(idea=idea,i=i,time=bars[i]['time'],delay=delay,reverse=reverse,side=side,
                net=net,stress=net-cost,cost=cost,funding=funding,mfe=max(swings),
                mae=min(swings),interim=interim,reason=reason,
                exit_test=net if trigger is None else trigger)


def replay(btc,bars,rates,start_index,cuts=()):
    first=btc[0]['time']
    if len(btc)!=len(bars) or start_index<100:
        raise ValueError('alignment')
    validate(bars,first)
    if not any(set(rates)==set(range(first,first+len(bars)*BAR,h*4*BAR)) for h in (8,4,2,1)) or any(
            not isfinite(x) or abs(x)>=1 for x in rates.values()):
        raise ValueError('funding gap')
    rows=[]
    free={}
    for i in range(start_index,len(bars)-6):
        if any(i<c<=i+6 for c in cuts):
            continue
        for idea,side in factory(btc,bars,i):
            if i<free.get(idea,0):
                continue
            free[idea]=i+4
            for delay in range(3):
                for reverse in (False,True):
                    rows.append(trade(bars,rates,i,idea,side,delay,reverse))
    verify(bars,rates,rows)
    diagnoses(bars,rates,rows)
    return rows


def summary(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[r['idea'],r['reverse'],r['delay']].append(r)
    results=[]
    for idea in IDEAS:
        for reverse in (False,True):
            for delay in range(3):
                seq=groups[idea,reverse,delay]
                loss=[r for r in seq if r['net']<0]
                results.append(dict(idea=idea,reverse=reverse,minutes=delay*15,n=len(seq),
                    net=fsum(x['net'] for x in seq),stress=fsum(x['stress'] for x in seq),
                    exit_test=fsum(x['exit_test'] for x in seq),loss=len(loss),
                    reasons=dict(Counter(x['reason'] for x in loss)),
                    median_mfe=median(r['mfe'] for r in loss) if loss else None,
                    median_mae=median(r['mae'] for r in loss) if loss else None,
                    above5=sum(r['interim']>=5 for r in loss)))
    return results


def historical(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('wrong source archive')
    all_rows=[]
    with zipfile.ZipFile(path) as z:
        btc=json.loads(z.read('archive/output/history.json'))['bars']
        validate(btc,btc[0]['time'])
        for coin in json.loads((HERE/'coins.json').read_text()):
            data=json.loads(z.read('alt-results/'+coin+'.json'))
            rows=replay(btc,data['bars'],{int(k):v for k,v in data['rates'].items()},100,[4032])
            for r in rows:
                r['coin']=coin
            all_rows.extend(rows)
    return {'early':summary([r for r in all_rows if r['i']<4032]),
            'late':summary([r for r in all_rows if r['i']>=4032]),
            'total':summary(all_rows)},all_rows


if __name__=='__main__':
    report,rows=historical(Path(sys.argv[1]))
    Path('study.json').write_text(json.dumps(report,allow_nan=False))
    import gzip
    with gzip.open('historic-trades.jsonl.gz','wt') as out:
        for row in rows:
            print(json.dumps(row,allow_nan=False),file=out)
    print(len(rows),'verified historical trades')

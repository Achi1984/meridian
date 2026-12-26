"""Read-only ALGO archive audit. python execution230.py [optional archive root]."""
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from history import guard
from liquidity170 import levels
from portfolio120 import write

HERE=Path(__file__).parent
FIELDS=('ts','bid','ask','bid1_usdt','ask1_usdt','bid20_usdt','ask20_usdt')
DIGEST='7f052762626e39286ac63938723cc87bf0a6ff53aee2df545cbaa20c993bcd4c'


def extract(root):
    guard()
    d=root/'m194/depth'
    spec=json.loads((d/'spec.json').read_bytes())
    if (spec['instId'],spec['ctValCcy'],spec['ctVal'],spec['lotSz'])!=('ALGO-USDT-SWAP','ALGO','10','1'):
        raise ValueError('instrument')
    books=json.loads((root/'m194/book').read_bytes())['data']
    for p in sorted(d.glob('[0-9]*.json')):
        b=json.loads(p.read_bytes())
        if int(b['ts'])!=int(p.stem):
            raise ValueError('timestamp')
        books.append(b)
    rows=[]
    for b in books:
        t=int(b['ts'])
        guard(t)
        bid,ask=levels(b['bids'],-1),levels(b['asks'],1)
        if len(ask)!=20 or len(bid)!=20:
            raise ValueError('depth')
        rows.append((t,bid[0][0],ask[0][0],*(sum(p*q*10 for p,q in side[:n])
                     for n in (1,20) for side in (bid,ask))))
    with (root/'m195relative/replay/signals.csv').open() as f:
        ts=[int(r['entry_ms']) for r in csv.DictReader(f)]
    return sorted(rows),sorted(ts)


def fixture():
    with (HERE/'books230.csv').open() as f:
        data=[(int(t),*map(D,vals)) for t,*vals in list(csv.reader(f))[1:]]
    with (HERE/'activity170.csv').open() as f:
        ts=[int(r['signal']) for r in csv.DictReader(f)]
    if sha256(repr((data,ts)).encode()).hexdigest()!=DIGEST:
        raise ValueError('archive mismatch')
    return data,ts


def audit(data,ts):
    guard()
    times=[r[0] for r in data]
    if times!=sorted(set(times)) or ts!=sorted(set(ts)) or len(times)<2 or not ts:
        raise ValueError('timeline')
    for t,b,a,b1,a1,b20,a20 in data:
        guard(t)
        if not (0<b<a and 0<b1<=b20 and 0<a1<=a20):
            raise ValueError('book')
    for t in ts:
        guard(t+6*60000)
    out=[]
    def metric(group,name,unit,values):
        out.append(dict(sample=group,metric=name,unit=unit,n=len(values),
                        minimum=float(min(values)) if values else None,
                        median=float(median(values)) if values else None,
                        maximum=float(max(values)) if values else None,
                        total=float(sum(values)) if unit=='indicator' else None))
    group='snapshot'
    metric(group,'spread','bp',[20000*(a-b)/(a+b) for t,b,a,*_ in data])
    metric(group,'sampling_gap','ms',[b-a for a,b in zip(times,times[1:])])
    for i,name in enumerate(FIELDS[3:],3):
        metric(group,name,'USDT',[r[i] for r in data])
    for n,i in ((1,3),(20,5)):
        metric(group,f'displayed_both_{n}_ge1000','indicator',
               [int(min(r[i:i+2])>=1000) for r in data])
    for offset in (0,5):
        group='signal' if offset==0 else 'planned_entry'
        points=[t+offset*60000 for t in ts]
        metric(group,'exact_book','indicator',[int(t in times) for t in points])
        metric(group,'book_in_same_minute','indicator',
               [int(any(t<=u<t+60000 for u in times)) for t in points])
    for k,u in [('actual_fill','USDT'),('send_to_ack','ms'),('send_to_fill','ms'),
                ('quote_to_receipt','ms'),('executable_depth','USDT'),('realized_slippage','bp')]:
        metric('archive',k,u,[])
    return out


def run(root=None):
    rows,ts=fixture()
    if root is not None and extract(Path(root))!=(rows,ts):
        raise ValueError('fixture vs raw data')
    result=audit(rows,ts)
    write(HERE/'execution230.csv',result)
    return result


if __name__=='__main__':
    run(*sys.argv[1:])

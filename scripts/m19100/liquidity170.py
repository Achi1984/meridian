"""M19.169, offline historical activity and displayed depth. No orders."""
import csv
from datetime import datetime, timezone
from decimal import Decimal as D
import io
import json
from pathlib import Path
from statistics import median
import sys
import time
from zipfile import ZipFile

LOCK = 1798758000000
Q = 900000
CAP = D('1000')
BP = D('10000')


def guard(ts):
    if type(ts) is not int or ts < 0 or max(ts,time.time_ns()//1000000) >= LOCK:
        raise ValueError('year lock')


def levels(rows, side):
    parsed = [(D(str(p)),D(str(q))) for p,q,*_ in rows]
    if not parsed or any(not p.is_finite() or not q.is_finite() or min(p,q)<=0 or
                         q!=int(q) for p,q in parsed):
        raise ValueError('level')
    if any((p2-p)*side<=0 for (p,_),(p2,_) in zip(parsed,parsed[1:])):
        raise ValueError('order')
    return parsed


def sweep(book,n,unit):
    qty = n
    amount = D(0)
    for i,(p,q) in enumerate(book,1):
        take = min(qty,q)
        amount += p*take*unit
        qty -= take
        if not qty:
            return amount,i
    return None,None


def model(book,unit):
    ts = int(book['ts'])
    guard(ts)
    asks,bids = levels(book['asks'],1),levels(book['bids'],-1)
    a,b = asks[0][0],bids[0][0]
    if b>=a or unit<=0:
        raise ValueError('crossed or invalid')
    mid = (a+b)/2
    n = int(CAP//(a*unit))
    out = dict(utc=datetime.fromtimestamp(ts/1000,timezone.utc).isoformat(),
               spread_bp=BP*(a-b)/mid,ask_depth=sum(p*q*unit for p,q in asks),
               bid_depth=sum(p*q*unit for p,q in bids),filled=False)
    while n>0:
        cost,ia = sweep(asks,n,unit)
        if cost is None:
            return out
        if cost<=CAP:
            break
        n-=1
    if n==0:
        return out
    proceeds,ib = sweep(bids,n,unit)
    if proceeds is None:
        return out
    qty = n*unit
    buy,sell = cost/qty,proceeds/qty
    out.update(filled=True,contracts=n,ask_levels=ia,bid_levels=ib,buy_usdt=cost,
               buy_vwap=buy,sell_vwap=sell,buy_depth_bp=BP*(buy-a)/mid,
               sell_depth_bp=BP*(b-sell)/mid,buy_mid_bp=BP*(buy-mid)/mid,
               sell_mid_bp=BP*(mid-sell)/mid,roundtrip_bp=BP*(buy-sell)/mid,
               roundtrip_usdt=cost-proceeds)
    return out


def activity(root,unit):
    archive = root/'m195relative/replay'
    signals = [int(x['entry_ms']) for x in csv.DictReader((archive/'signals.csv').open())]
    if signals!=sorted(set(signals)) or len(signals)!=123:
        raise ValueError('signals')
    for ts in signals:
        guard(ts+720*60000)
    need = {ts-i*Q for ts in signals for i in range(1,97)}
    dates = {datetime.fromtimestamp(ts//1000,timezone.utc).date().isoformat() for ts in need}
    wanted = dates | {d[:7] for d in dates}
    volumes = {}
    prefix = 'perp-ALGOUSDT-15m-'
    for path in sorted((root/'m194/cache').glob(prefix+'*.zip')):
        if path.stem[len(prefix):] not in wanted:
            continue
        with ZipFile(path) as z, z.open(z.namelist()[0]) as f:
            for row in csv.reader(io.TextIOWrapper(f)):
                if not row[0].isdigit():
                    continue
                ts = int(row[0])
                guard(ts+Q)
                if ts in need:
                    v = D(row[7])
                    if not v.is_finite() or v<0 or volumes.setdefault(ts,v)!=v:
                        raise ValueError('volume')
    if set(volumes)!=need:
        raise ValueError('missing 15m candles')
    rows = []
    for t in signals:
        total = sum(volumes[t-i*Q] for i in range(1,97))
        raw = json.loads((root/f'm195/chunks/{t}-0.json').read_bytes())
        q = {}
        for bar in raw:
            ts = int(bar[0])
            guard(ts+60000)
            if not t<=ts<t+6*60000:
                continue
            if (ts in q or bar[8]!='1' or D(bar[5])*unit!=D(bar[6])
                    or not D(bar[7]).is_finite() or D(bar[7])<0):
                raise ValueError('OKX minute')
            q[ts] = D(bar[7])
        vals = [q[t+i*60000] for i in range(6)]
        rows.append(dict(signal=t,quote24h=total,quote15m=volumes[t-Q],
                         prior_minute=vals[4],prior5m=sum(vals[:5]),
                         entry_minute_ex_post=vals[5]))
    ref = next(x for x in csv.DictReader((archive/'liquidity.csv').open()) if x['symbol']=='ALGO')
    hist = [r['quote24h'] for r in rows]
    if any(abs(actual-D(ref[key+'_quote_usdt_24h']))>D('.0051')
           for key,actual in [('min',min(hist)),('median',median(hist))]):
        raise ValueError('reference mismatch')
    return rows


def save(name,rows):
    with open(name,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,10) if isinstance(v,D) else v for k,v in row.items()})


def run(root):
    guard(0)
    d = root/'m194/depth'
    spec = json.loads((d/'spec.json').read_bytes())
    if spec['instId']!='ALGO-USDT-SWAP' or spec['ctValCcy']!='ALGO' or spec['lotSz']!='1':
        raise ValueError('instrument')
    unit = D(spec['ctVal'])
    books = [json.loads((root/'m194/book').read_bytes())['data'][0]]
    for path in sorted(d.glob('[0-9]*.json')):
        b = json.loads(path.read_bytes())
        if int(b['ts'])!=int(path.stem):
            raise ValueError('timestamp')
        books.append(b)
    if len(set(b['ts'] for b in books))!=len(books):
        raise ValueError('duplicate')
    rows = [model(b,unit) for b in books]
    hist = activity(root,unit)
    save('depth170.csv',rows)
    save('activity170.csv',hist)
    print(rows[0]['utc'],rows[-1]['utc'],len(rows),sum(r['filled'] for r in rows))
    for group in [hist,rows]:
        for k in group[0]:
            vals = [r[k] for r in group if type(r.get(k)) is D]
            if vals:
                print(k,*[round(x,5) for x in [min(vals),median(vals),max(vals)]])
    for k in ('prior_minute','prior5m','entry_minute_ex_post'):
        print(k,'below 1000',sum(x[k]<CAP for x in hist))
    with (root/'m194ctx/matched.csv').open() as f:
        ctx = list(csv.DictReader(f))
    for row in ctx:
        guard(int(row['entry']))
    print('m194ctx',len(ctx),sum(bool(r['buy'] and r['sell']) for r in ctx))


if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'))

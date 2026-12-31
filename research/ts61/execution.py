"""Frozen diagnostics. No order placement or portfolio changes."""
import csv
import math
import statistics
from minutes import ROOT,read,ms,key

def first_quote(rows,asset,t,direction,units,max_delay_ms):
    """Requires an externally verified contiguous feed. Never skip thin levels."""
    if direction not in (-1,1) or not math.isfinite(units) or units<=0:
        raise ValueError('invalid request')
    relevant=[q for q in rows if q['instrument']==asset and q['received']>=t]
    if not relevant:
        return None
    q=min(relevant,key=lambda z:z['received'])
    if not (t<=q['exchange']<=q['received']<=t+max_delay_ms):
        return None
    bid,ask,b,a=[q[k] for k in ('bid','ask','bid_units','ask_units')]
    if not all(math.isfinite(x) and x>0 for x in (bid,ask,b,a)) or bid>=ask:
        return None
    px,size=(ask,a) if direction==1 else (bid,b)
    return px if size>=units else None

def audit():
    events=read('../ts51/data/events.json')
    w=read('wld.json')
    bars=read('candles.json')
    rows=[]
    spans=[]
    def record(name,leg,start,model,price,side,seen,receipt):
        asset=name.split('-')[0]
        bar=bars[key(asset,seen)]
        if seen<model or receipt<seen:
            raise ValueError('clock')
        px=None
        if bar:
            if key(asset,seen)!=asset+':'+bar[0] or bar[-1]!='1':
                raise ValueError('wrong candle')
            if float(bar[5])>0:
                px=float(bar[1])
        rows.append(dict(strategy=name,leg=leg,start=start,model=model,reference=price,
                         side=side,observed_or_log=seen,receipt_or_log=receipt,
                         delay_min=(seen-model)/60000,minute_open=px,
                         adverse_bp=None if px is None else side*(px/price-1)*10000,
                         quote_price=None,exchange_fill=None))
    jobs={}
    for j in read('jobs.json'):
        (leg,entry,exit_at),=j['events']
        lo,hi=map(ms,j['times'])
        k=(j['minutes'],leg,entry,exit_at)
        if k in jobs or lo>hi or lo<(exit_at or entry):
            raise ValueError('job')
        jobs[k]=hi
    for minutes in (120,240):
        name=f'ALGO-{minutes}'
        for r in events[name.lower()]:
            t,u=r['at'],r['exit_time']
            if u-t!=minutes*60000 or abs(r['entry']*r['qty']-1000)>.001:
                raise ValueError('model')
            spans.append((t,u,name,1000))
            for leg,at,p,d in [('entry',t,r['entry'],1),('exit',u,r['price'],-1)]:
                seen=jobs.pop((minutes,leg,t,None if d==1 else u))
                record(name,leg,t,at,p,d,seen,seen)
    if jobs:
        raise ValueError('orphan')
    for r in w['ledger']:
        t,u,d=r['entry_ms'],r['exit_bar_ms'],r['side']
        spans.append((t,u+1800000,'WLD',100))
        record('WLD','entry',t,t,r['entry_fill'],d,r['signal_observed_ms'],r['entry_receipt_ms'])
        record('WLD','exit',t,u,r['exit_fill'],-d,r['exit_receipt_ms'],r['exit_receipt_ms'])
    r=w['position']
    record('WLD','open',r['entryAt'],r['entryAt'],r['entryFill'],r['side'],
           r['signal_observed_ms'],r['entry_receipt_ms'])
    return rows,spans

def overlap(spans):
    times=sorted({v for t,u,_,_ in spans for v in (t,u)})
    peak=both=triple=0
    for a,b in zip(times,times[1:]):
        active=[(s,n) for t,u,s,n in spans if t<=a<u]
        peak=max(peak,sum(n for _,n in active))
        if {'ALGO-120','ALGO-240'}<={s for s,n in active}:
            both+=b-a
            if any(s=='WLD' for s,n in active):
                triple+=b-a
    return peak,both/3600000,triple/3600000

if __name__=='__main__':
    rows,spans=audit()
    with (ROOT/'legs.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    for name in ('ALGO-120','ALGO-240','WLD'):
        for leg in ('entry','exit','open'):
            sub=[r for r in rows if r['strategy']==name and r['leg']==leg]
            if sub:
                x=[r['adverse_bp'] for r in sub if r['adverse_bp'] is not None]
                print(name,leg,len(sub),statistics.median(r['delay_min'] for r in sub),
                      len(x),statistics.median(x) if x else None)
    print('peak, both hours, triple hours',overlap(spans))

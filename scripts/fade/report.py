from collect import TIMES
import csv
import json
from pathlib import Path
from statistics import mean
from datetime import datetime
from zoneinfo import ZoneInfo


def fill(levels, size, quote):
    qty = value = 0.
    for p, q in levels:
        p, q = float(p), float(q)
        take = min(q, size / p if quote else size)
        qty += take
        value += take*p
        size -= take*p if quote else take
        if size < 1e-10:
            return qty, value
    raise ValueError("depth")


def signal(r,s):
    books=r['quotes']
    ref=books['0']['mid']
    initial=books['30000']['mid']-ref
    now=books[str(s*1000)]
    if abs(initial)*10000 < 30*ref or initial*(now['mid']-ref)<=0:
        return None
    side=-1 if initial>0 else 1
    extreme=now['high' if side<0 else 'low']
    retrace=1-(now['mid']-ref)/(extreme-ref)
    bid,ask=[sum(x[1] for x in now[k][:5]) for k in ('b','a')]
    skew=side*(bid-ask)/(bid+ask)
    pre,post=r['tape']['vol']
    if pre<=0 or post<=0:
        raise ValueError('volume')
    multiple=10*post/pre
    return dict(side=side,impulse=10000*initial/ref,skew=skew,multiple=multiple,retrace=retrace,
                book=skew>=.1,volume=multiple>=3,exhaust=retrace>=.2)


def execute(entry,close,window,side,mode):
    own,other=('b','a') if side==1 else ('a','b')
    if mode=='maker':
        limit=entry[own][0][0]
        through=window['sell' if side==1 else 'buy']
        if through is None or side*(limit-through)<=0:
            return dict(filled=0,gross=0.,cost=0.,net=0.,stress=0.)
        qty,value=1000/limit,1000
        charge=.0002
    else:
        qty,value=fill(entry[other],1000,True)
        charge=.0011
    _,end=fill(close[own],qty,False)
    gross=side*(end-value)
    cost=value*charge+end*.0011
    return dict(filled=1,gross=gross,cost=cost,net=gross-cost,stress=gross-2*cost)


def summarize(rows):
    live=[r for r in rows if r['filled']]
    longs=sum(r['side']==1 for r in live)
    shorts=len(live)-longs
    def avg(k,trim=0):
        xs=sorted(r[k] for r in live)
        return mean(xs[:len(xs)-trim]) if len(xs)>trim else ''
    return dict(signals=len(rows),fills=len(live),long=longs,short=shorts,
                per_signal=mean(r['net'] for r in rows) if rows else '',
                per_fill=avg('net'),double=avg('stress'),ex5=avg('net',5),
                double_ex5=avg('stress',5),passes=int(min(longs,shorts)>=10 and avg('stress',5)>0))


def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def run():
    with open('calendar.csv') as f:
        events={r['day']:r['kind'] for r in csv.DictReader(f) if r['day']>='2024'}
    ledger=[]
    audit=[]
    seen=set()
    coins=['ETHUSDT','BTCUSDT']
    for path in sorted(Path('.').glob('books*.jsonl')):
        for line in path.read_text().splitlines():
            r=json.loads(line)
            d,c=r['day'],r['coin']
            period='2024-25' if d<'2026' else '2026'
            if (d,c) in seen or int(datetime.fromisoformat(d+'T08:30').replace(tzinfo=ZoneInfo('America/New_York')).timestamp()*1000)!=r['start']:
                raise ValueError('duplicate or time')
            seen.add((d,c))
            b=r['quotes']
            audit.append(dict(day=d,coin=c,kind=events[d],error=str(r.get('errors','')),
                              change_bp=10000*(b['30000']['mid']/b['0']['mid']-1) if b else ''))
            if not b:
                continue
            for s in TIMES:
                values=signal(r,s)
                if values is None:
                    continue
                for mode in ('maker','taker'):
                    result=execute(b[str(s*1000+500)],b['1800500'],r['tape']['windows'][str(s)],values['side'],mode)
                    ledger.append(dict(day=d,coin=c,period=period,kind=events[d],delay=s,mode=mode,**values,**result))
    if seen!={(d,c) for d in events for c in coins}:
        raise ValueError('incomplete manifest')
    write('coverage',audit)
    write('ledger',ledger)
    summary=[]
    for period in ('2024-25','2026'):
        for c in coins:
            for s in TIMES:
                for mode in ('maker','taker'):
                    sample=[r for r in ledger if (r['period'],r['coin'],r['delay'],r['mode'])==(period,c,s,mode)]
                    keys=['book','volume','exhaust']
                    for group in ['base',*keys,'combined']:
                        subset=[r for r in sample if group=='base' or (all(r[k] for k in keys) if group=='combined' else r[group])]
                        summary.append(dict(period=period,coin=c,delay=s,mode=mode,group=group,**summarize(subset)))
    write('summary',summary)


if __name__=='__main__':
    run()

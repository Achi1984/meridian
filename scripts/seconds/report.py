"""Reproduce the fixed #2288 scenarios. All cash results in USDT per 1000."""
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
    raise ValueError('depth')


def trade(entry, exit_book, side):
    qty, cost = fill(entry['a' if side == 1 else 'b'], 1000, True)
    _, end = fill(exit_book['b' if side == 1 else 'a'], qty, False)
    gross = side*(end-cost)
    fees = (cost+end)*.0006
    slip = (cost+end)*.0005
    return dict(qty=qty, gross=gross, fees=fees, slip=slip, net=gross-fees-slip,
                stress=gross-2*(fees+slip))


def summarize(rows):
    live = [r for r in rows if r['status']=='ok']
    def avg(key, trim=0):
        xs = sorted(r[key] for r in live)
        return mean(xs[:len(xs)-trim]) if len(xs)>trim else ''
    longs = sum(r['side']==1 for r in live)
    shorts = len(live)-longs
    return dict(signals=len(rows), n=len(live), long=longs, short=shorts,
                gross=avg('gross'), net=avg('net'), double=avg('stress'),
                ex5=avg('net',5), double_ex5=avg('stress',5),
                passes=int(min(longs, shorts)>=10 and avg('stress',5)>0))


def write(name, rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)), lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in row.items()})


def run(pattern='snapshot[0-3].jsonl'):
    with open('calendar.csv') as f:
        events={r['day']:r for r in csv.DictReader(f) if r['day']>='2024' and r['score'] not in ('','0')}
    records={}
    for path in sorted(Path('.').glob(pattern)):
        for line in path.read_text().splitlines():
            r=json.loads(line)
            key=r['day'],r['coin']
            if key in records:
                raise ValueError('duplicate')
            records[key]=r
    ledger=[]
    for day,e in events.items():
        start=int(datetime.fromisoformat(day+'T08:30').replace(tzinfo=ZoneInfo('America/New_York')).timestamp()*1000)
        side=-1 if int(e['score'])>0 else 1
        for coin in ('BTCUSDT','ETHUSDT'):
            record=records[day,coin]
            if record['start']!=start:
                raise ValueError('time')
            quotes=record['quotes']
            for delay in (1,5,15,30,60):
                for lag in (500,2000):
                    row=dict(day=day,period='2024-25' if day<'2026' else '2026',kind=e['kind'],
                             strict=int(e['strict']),coin=coin,delay=delay,lag=lag,side=side,status='ok')
                    ledger.append(row)
                    a,b=[quotes.get(str(t*1000+lag)) for t in (delay,900)]
                    if not a or not b:
                        row['status']='missing'
                        continue
                    row.update(entry=a['ts'],exit=b['ts'])
                    if not a['ok'] or not b['ok']:
                        row['status']='invalid'
                        continue
                    try:
                        row.update(trade(a,b,side))
                    except ValueError:
                        row['status']='depth'
    write('ledger',ledger)
    summary=[]
    for period,coin,delay,lag in sorted(set((r['period'],r['coin'],r['delay'],r['lag']) for r in ledger)):
        sample=[r for r in ledger if (r['period'],r['coin'],r['delay'],r['lag'])==(period,coin,delay,lag)]
        for kind in ('all','CPI','NFP'):
            for strict in (0,1):
                subset=[r for r in sample if r['strict']>=strict and kind in ('all',r['kind'])]
                summary.append(dict(period=period,coin=coin,delay=delay,lag=lag,kind=kind,strict=strict,**summarize(subset)))
    write('summary',summary)


if __name__=='__main__':
    run()

"""M13.61. Fixed OKX half fills from #2380, signed proxy funding in USDT."""
import csv
from source65 import paths
from datetime import date
from math import fsum, isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'ok60'
MIN = 60000


def postings(r, previous, amount, end_ms, partial_ms):
    """Apply (entry,exit] and settle before reducing at equal timestamps."""
    if not (0 < end_ms <= 7200*MIN and isfinite(amount) and amount>0):
        raise ValueError('trade')
    if partial_ms is not None and not 0 < partial_ms < end_ms:
        raise ValueError('partial')
    bars = r['bars']
    entry = bars['0'][0]
    if not isfinite(entry) or entry <= 0:
        raise ValueError('entry price')
    for key in sorted(r['rates'], key=int):
        i = int(key)
        offset = r['offset'][key]
        if not (0 <= i <= 7200 and 0 <= offset < MIN):
            raise ValueError('timestamp')
        ms = i*MIN+offset
        if not 0 < ms <= end_ms:
            continue
        rate = r['rates'][key]
        if i == 0:
            # Positive offset just after entry. Never index the last path bar.
            mark = previous[r['inst']]
            if '-1' in bars and (bars['-1'][2]!=mark or bars['-1'][3]<=0):
                raise ValueError('bad previous minute')
        else:
            prior = bars[str(i-1)]
            if not prior[3] > 0:
                raise ValueError('absent prior trade')
            mark = prior[2]
        if not (isfinite(rate) and abs(rate)<=1 and isfinite(mark) and mark>0):
            raise ValueError('invalid payment')
        weight = .5 if partial_ms is not None and ms > partial_ms else 1.
        cash = weight*amount/entry*mark*rate
        yield dict(ms=ms,rate=rate,proxy=mark,weight=weight,cash=cash)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def run(reference=None):
    prev={r['inst']:float(r['close']) for r in read(HERE/'previous.csv')}
    fills=[r for r in read(OLD/'fills.csv') if r['mode']=='half' and r['bp']=='10']
    todo={(r['coin'],r['day']):r for r in fills}
    if len(todo)!=45 or len(fills)!=45:
        raise ValueError('unexpected cohort')
    totals=[]
    details=[]
    for r in paths():
        coin=r['inst'].replace('-USDT-SWAP','USDT')
        day=r['day']
        trade=todo.pop((coin,day),None)
        if trade is None:
            continue
        if not date(2021,12,1)<=date.fromisoformat(day)<=date(2026,11,25) or trade['side']!='-1':
            raise ValueError('scope')
        end=int(trade['minutes'])*MIN
        part=int(float(trade['partial']))*MIN if trade['partial'] else None
        amount=float(trade['amount'])
        entry=r['bars']['0'][0]
        payments=list(postings(r,prev,amount,end,part))
        times=sorted(map(int,r['rates']))
        if (not times or times[0]!=0 or times[-1]!=7200 or
                any(b-a not in {60,120,240,360,480} for a,b in zip(times,times[1:]))):
            raise ValueError('missing payments')
        details.extend(dict(coin=coin,**p) for p in payments)
        total=fsum(p['cash'] for p in payments)
        # Independent per-payment adverse/favourable shifts. No re-sizing.
        shock=.01*fsum(abs(p['cash']) for p in payments)
        if reference is not None:
            triples=[(p['ms'],p['rate'],p['proxy']) for p in payments]
            check=reference(amount,entry,end,part,triples)
            if not isfinite(check) or abs(check-total)>1e-10:
                raise ValueError('reference mismatch')
        old=float(trade['funding'])
        if not any(p['ms']<MIN for p in payments) and abs(old-total)>1e-9:
            raise ValueError('unexpected difference')
        totals.append(dict(day=day,coin=coin,end_ms=end,partial_ms=part,amount=amount,
            entry=entry,count=len(payments),legacy=old,proxy=total,adverse=total-shock,
            favorable=total+shock,fixed_net=float(trade['net'])-old+total))
    if todo or len({r['coin'] for r in totals})!=45:
        raise ValueError('missing or ambiguous paths')
    totals.sort(key=lambda t:(t['day'],t['coin']))
    details.sort(key=lambda t:(t['coin'],t['ms']))
    write('cash.csv',totals)
    for i in range(0,len(details),400):
        write(f'payments{i//400}.csv',details[i:i+400])
    print(len(details), {k:fsum(t[k] for t in totals) for k in ('legacy','proxy','adverse','favorable','fixed_net')})
    return totals


if __name__=='__main__':
    from independent65.reference import funding
    run(funding)

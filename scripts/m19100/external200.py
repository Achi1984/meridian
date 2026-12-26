"""RE11–15. Offline reconciliation of published historical simulation data."""
from collections import defaultdict,deque
from datetime import datetime,timezone
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import median
import csv
import io
import sys
import time

FILES = {
    'btc':('btc/trades.csv','e9739a49d7940800320309e491603b8114e0f358207cee8191ef80226ec60a3b'),
    'india':('india/trades.csv','ff32ce83070191dd5fd1900d1ad35c63dff3deb2fe412af350613dac9aff8d8d'),
    'obv':('obv/obv_trades.csv','f03028d71e07ae095f6e57135ec16eed37439b53445adda342f176af27dc75cc')}
LOCK = 1798758000


def stamp(s):
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    if max(t.timestamp(),time.time())>=LOCK:
        raise ValueError('year lock')
    return t


def check(a,b):
    if not a.is_finite() or not b.is_finite() or abs(a-b)>D('0.000001'):
        raise ValueError((a,b))


def read(root,key):
    path,digest = FILES[key]
    raw = (root/path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError('changed artifact')
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))


def bitcoin(rows):
    cash = D('10000')
    ledger = []
    for r in rows:
        t,u = stamp(r['entry_time']),stamp(r['exit_time'])
        if r['is_open']!='False' or u<t or (ledger and t<ledger[-1][0]):
            raise ValueError('trade sequence')
        qty = D(r['qty_btc'])
        x,y = (qty*D(r[k+'_price']) for k in ('entry','exit'))
        for key,amount in [('entry',x),('exit',y)]:
            check(amount,D(r[key+'_notional_usdt']))
            check(amount/1000,D(r[key+'_fee_usdt']))
        fee = (x+y)/1000
        check(y-x,D(r['gross_pnl_usdt']))
        check(y-x-fee,D(r['net_pnl_usdt']))
        hold = (u-t).total_seconds()/3600
        if float(r['hours_held'])!=4*int(r['bars_held']):
            raise ValueError('bar duration')
        check(x,min(cash*D(r['size_fraction_of_equity']),cash/D('1.001')))
        cash += y-x-fee
        ledger.append((u,y-x,fee,hold))
    return ledger,0


def india(rows):
    held = defaultdict(deque)
    ledger = []
    flows = D(0)
    prior = None
    for r in rows:
        t = stamp(r['date'])
        qty,p = int(r['shares']),D(r['price'])
        buy = r['side']=='BUY'
        if (prior and t<prior) or qty<=0 or p<=0 or r['side'] not in ('BUY','SELL'):
            raise ValueError('fill')
        prior = t
        check(qty*p,D(r['gross_value']))
        check(qty*p/500,D(r['transaction_cost']))
        flow = (-qty*p if buy else qty*p)-qty*p/500
        check(flow,D(r['net_cash_flow']))
        flows += flow
        lots = held[r['symbol']]
        if buy:
            lots.append([t,qty,p])
            continue
        left = qty
        cost = D(0)
        duration = 0
        while left:
            if not lots:
                raise ValueError('inventory')
            a,n,x = lots[0]
            take=min(left,n)
            left-=take
            cost+=take*x
            duration+=take*(t-a).days*24
            lots[0][1]-=take
            if not lots[0][1]:
                lots.popleft()
        ledger.append((t,qty*p-cost,(qty*p+cost)/500,duration/qty))
    open_cost=sum(q*p for lots in held.values() for _,q,p in lots)
    check(flows+open_cost*D('1.002'),sum(g-f for _,g,f,_ in ledger))
    return ledger,sum(bool(v) for v in held.values())


def obv(rows):
    ledger=[]
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        t,u=stamp(a['date']),stamp(b['date'])
        if a['action']!='BUY' or not b['action'].startswith('SELL') or u<t:
            raise ValueError('pair')
        q=D(a['shares'])
        check(q,D(b['shares']))
        x,y=q*D(a['price']),q*D(b['price'])
        check(x,D(a['cost'])*D('.999'))
        check(y*D('.999'),D(b['value']))
        fee=D(a['cost'])/1000+y/1000
        check(y-x-fee,D(b['profit']))
        ledger.append((u,y-x,fee,(u.date()-t.date()).days*24))
    return ledger,0


def summarize(key,period,entries,open_names):
    amounts=[g-f for _,g,f,_ in entries]
    ans=dict(source=key,period=period,n=len(entries),open_names_at_archive_end=open_names,
             wins=sum(v>0 for v in amounts),losses=sum(v<0 for v in amounts),
             median_hours=round(median(r[3] for r in entries),2),
             min_hours=round(min(r[3] for r in entries),2),
             max_hours=round(max(r[3] for r in entries),2),
             gross=round(sum(r[1] for r in entries),2),
             fees=round(sum(r[2] for r in entries),2))
    for k in (1,2):
        groups=defaultdict(D)
        for t,g,f,_ in entries:
            groups[t.isocalendar()[:2]]+=g-k*f
        vals=sorted(groups.values())
        ans.update({'weeks':len(vals),f'net{k}':round(sum(vals),2),
                    f'ex5_{k}':round(sum(vals[:-5]),2) if len(vals)>5 else None})
    return ans


def run(root):
    for key,fn in [('btc',bitcoin),('india',india),('obv',obv)]:
        ledger,open_names = fn(read(root,key))
        yield summarize(key,'total',ledger,open_names)
        for year in sorted(set(r[0].year for r in ledger)):
            yield summarize(key,year,[r for r in ledger if r[0].year==year],open_names)


if __name__=='__main__':
    data=list(run(Path(sys.argv[1])))
    with Path(__file__).with_name('external200.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)

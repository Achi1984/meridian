"""RE06–10. Offline gross ledger and historical exit-amount frequencies."""
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo
import csv
import io
import sys
import time

REV = '623c998f54a917d8e18366382af92e22fb755910'
SOURCES = {
    'hunter3bp-es-15min-trades.csv':(
        '1b532c2f57ed42b2c8deec06462821e5d3e4986c282ae76b341da28f9d7f69fe',
        'ES 12-26','Hunter3BP_NT',50,23,D('6125')),
    'hunterkillshot-nq-10min-trades.csv':(
        'cd373fcb4b8126615b04748227ddc7e91080d8ea33aa2259e977d5eb0130a567',
        'NQ 12-26','Hunter_KillShot_NT',20,214,D('34530'))}
ZONE = ZoneInfo('America/New_York')
SPLIT = datetime(2026,8,1,tzinfo=ZONE)
LOCK = datetime(2027,1,1,tzinfo=ZoneInfo('Europe/Vienna')).timestamp()
FEES = ('Commission','Clearing Fee','Exchange Fee','IP Fee','NFA Fee')


def stamp(v):
    x = datetime.strptime(v,'%d/%m/%Y %H:%M:%S').replace(tzinfo=ZONE)
    if max(time.time(),x.timestamp())>=LOCK:
        raise ValueError('year lock')
    return x


def money(s):
    value = D(s.replace('$','').replace(',',''))
    if not value.is_finite():
        raise ValueError('amount')
    return value


def parse(name,raw):
    digest,instrument,strategy,point,count,final = SOURCES[name]
    if sha256(raw).hexdigest()!=digest:
        raise ValueError('source changed')
    rows = []
    total = D(0)
    for i,r in enumerate(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))),1):
        a,b = stamp(r['Entry time']),stamp(r['Exit time'])
        q = int(r['Qty'])
        side = r['Market pos.']
        if (int(r['Trade number'])!=i or r['Instrument']!=instrument or r['Account']!='Backtest'
            or r['Strategy']!=strategy or side not in ('Long','Short') or q<1 or a>b
            or (rows and a<rows[-1][1]) or any(money(r[f])!=0 for f in FEES)):
            raise ValueError('invalid ledger')
        pnl = (money(r['Exit price'])-money(r['Entry price']))*q*point*(1 if side=='Long' else -1)
        total += pnl
        if money(r['Profit'])!=pnl or money(r['Cum. net profit'])!=total:
            raise ValueError('amount mismatch')
        rows.append((a,b,q,pnl,side))
    if len(rows)!=count or total!=final:
        raise ValueError('published totals')
    return rows


def modal(values):
    counts = Counter(values)
    if not counts:
        raise ValueError('empty training group')
    first,n = counts.most_common(1)[0]
    return first,n,tuple(k for k,v in counts.items() if v==n)


def learn(rows):
    early = [r for r in rows if r[1]<SPLIT]
    return dict(win=modal(r[3] for r in early if r[3]>0),
                loss=modal(r[3] for r in early if r[3]<0),
                qty=modal(r[2] for r in early))


def stats(name,label,rows,model):
    minutes = [(b.timestamp()-a.timestamp())/60 for a,b,*_ in rows]
    result = dict(source=name,period=label,n=len(rows),long=sum(r[4]=='Long' for r in rows),
                  wins=sum(r[3]>0 for r in rows),losses=sum(r[3]<0 for r in rows),
                  qty_min=min(r[2] for r in rows),qty_max=max(r[2] for r in rows),
                  same_stamp=minutes.count(0),median_min=median(minutes),max_min=max(minutes))
    for k,(mode,n,ties) in model.items():
        result.update({k+'_mode':mode,k+'_train_count':n,k+'_ties':len(ties),
                       k+'_hits':sum(r[2 if k=='qty' else 3]==mode for r in rows)})
    result['hits'] = sum(r[2]==model['qty'][0] and r[3] in
                         (model['win'][0],model['loss'][0]) for r in rows)
    result['hits_any_tie'] = sum(r[2] in model['qty'][2] and
                                 r[3] in model['win'][2]+model['loss'][2] for r in rows)
    for cost in (0,10,20):
        weeks = defaultdict(D)
        net = peak = dd = D(0)
        for _,exit_time,q,pnl,_ in rows:
            net += pnl-cost*q
            peak = max(peak,net)
            dd = max(dd,peak-net)
            weeks[exit_time.isocalendar()[:2]] += pnl-cost*q
        result.update({f'usd_{cost}':net, f'dd_{cost}':dd,'weeks':len(weeks),
                       f'ex5_{cost}':sum(sorted(weeks.values())[:-5]) if len(weeks)>5 else None})
    return result


def run(root):
    for name in SOURCES:
        rows = parse(name,(root/name).read_bytes())
        if any(a<SPLIT<=b for a,b,*_ in rows):
            raise ValueError('trade across split')
        model = learn(rows)
        for label,part in [('all',rows),('May-Jul',[r for r in rows if r[1]<SPLIT]),
                           ('Aug-Oct',[r for r in rows if r[0]>=SPLIT])]:
            yield stats(name,label,part,model)


if __name__=='__main__':
    data = list(run(Path(sys.argv[1])))
    with Path(__file__).with_name('external195.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)

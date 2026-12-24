"""M13.54 descriptive checks of the frozen #2372 fills. No policy selection."""
import csv
import hashlib
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import fsum, isclose, isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
START, CUT, END = date(2021,12,1), date(2024,1,1), date(2026,12,1)
DAY = timedelta(days=1)
MODES = ('base','half','depth','funding','combined')
RATES = {'normal':10,'double':20}


def direction(day, opens):
    if not START <= day < END - 5*DAY:
        raise ValueError('outside study')
    prior, last = opens[day-31*DAY], opens[day-DAY]
    if not all(isfinite(x) and x>0 for x in (prior,last)):
        raise ValueError('invalid BTC open')
    move = 100*(last/prior-1)
    if abs(move)>5+1e-12:
        raise ValueError('not flat')
    return move, 'negative' if last<prior else 'positive' if last>prior else 'zero'


def period(day):
    if day >= CUT:
        return 'late'
    return 'early' if day+5*DAY<CUT else 'crossing'


def stats(points):
    weekly = Counter()
    for day, net in points:
        weekly[day-day.weekday()*DAY] += net
    total = fsum(v for _,v in points)
    winners = sorted((v for v in weekly.values() if v>0), reverse=True)
    top = fsum(winners[:5])
    return dict(n=len(points), wins=sum(v>0 for _,v in points), weeks=len(weekly),
                net=total, top5weeks=top, ex5=total-top,
                top5_pct_positive=100*top/fsum(winners) if winners else None)


def source():
    btc = {}
    manifest = (ROOT/'risk/files.sha256').read_text().splitlines()
    for i in range(8):
        digest, name = manifest[i].split()
        path = ROOT/name
        if name != f'days{i}.csv' or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('unexpected daily archive')
        with path.open() as f:
            for coin,day,x,_,vol in csv.reader(f):
                if coin!='BTCUSDT' or day=='missing' or day>=END.isoformat():
                    continue
                d=date.fromisoformat(day)
                if d in btc or not float(vol)>0:
                    raise ValueError('BTC coverage')
                btc[d]=float(x)
    events = ROOT/'events2329.csv'
    if hashlib.sha256(events.read_bytes()).hexdigest()!='5c1a8b49b70f71f014799a6bea9c7f65f285762ae90393dbec16f37b91a9500c':
        raise ValueError('events hash')
    labels={}
    with events.open() as f:
        for r in csv.DictReader(f):
            if r['age']=='7' and r['phase']=='flat' and r['short']:
                d=date.fromisoformat(r['day'])
                move,label=direction(d,btc)
                if not isclose(move,float(r['btc']),rel_tol=0,abs_tol=5.1e-7):
                    raise ValueError('phase mismatch')
                labels[r['coin'],d]=label
    if len(labels)!=185:
        raise ValueError('event count')
    return labels


def run():
    labels=source()
    path=ROOT/'guard50'
    groups=defaultdict(list)
    seen=set()
    parts=b''.join((path/f'fills.part{i:02}').read_bytes() for i in range(14))
    for r in csv.DictReader(parts.decode().splitlines()):
        scenario=r['scenario']
        if scenario not in RATES:
            continue
        mode,day,value=r['mode'],date.fromisoformat(r['day']),float(r['net'])
        key=mode,scenario,day
        if mode not in MODES or key in seen or int(r['bp'])!=RATES[scenario] or not isfinite(value):
            raise ValueError('invalid ledger')
        seen.add(key)
        for group,label in [('full','all'),('sign',labels[r['coin'],day]),
                            ('year',str(day.year)),('period',period(day))]:
            groups[mode,scenario,group,label].append((day,value))
    with (path/'results.csv').open() as f:
        ref={(r['mode'],r['scenario']):r for r in csv.DictReader(f)}
    rows=[]
    for mode in MODES:
        for scenario in RATES:
            old=ref[mode,scenario]
            for group,levels in [('full',['all']),('sign',['negative','zero','positive']),
                                 ('period',['early','crossing','late']),
                                 ('year',map(str,range(START.year,END.year+1)))]:
                count=0
                total=0.
                for label in levels:
                    row=stats(groups[mode,scenario,group,label])
                    count+=row['n']
                    total+=row['net']
                    if group=='full' and abs(row['ex5']-float(old['ex5']))>1e-7:
                        raise ValueError('week reconciliation')
                    if label in ('early','late') and abs(row['net']-float(old[label]))>1e-7:
                        raise ValueError('split reconciliation')
                    rows.append(dict(mode=mode,scenario=scenario,group=group,label=label,**row))
                if count!=int(old['n']) or abs(total-float(old['net']))>1e-7:
                    raise ValueError('ledger reconciliation')
    with (HERE/'phases.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:f'{v:.8f}' if isinstance(v,float) else v for k,v in r.items()})


if __name__=='__main__':
    run()

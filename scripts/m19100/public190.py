"""RE01–03: descriptive replay of published HunterBreakOut hypothetical log."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
import time

URL = ('https://raw.githubusercontent.com/HuntersAlgo/huntersalgo-results/'
       '623c998f54a917d8e18366382af92e22fb755910/hunterbreakout/hunterbreakout-trades.json')
DIGEST = '61ae48b864f5f79ba447f20ffd0e3ec18d06a01e65af0755b37206d954f440ba'
LOCK = 1798758000000


def stamp(value):
    dt = datetime.strptime(value,'%m/%d/%Y %I:%M:%S %p')
    if dt.year>=2027 or time.time_ns()//1000000>=LOCK:
        raise ValueError('year lock')
    return dt


def money(s):
    v = s.replace('$','').replace(',','')
    return -D(v[1:-1]) if v.startswith('(') and v.endswith(')') else D(v)


def parse(raw):
    if sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('source changed')
    logs = []
    total = D(0)
    for i,r in enumerate(json.loads(raw,parse_float=D),1):
        a,b = stamp(r['entryTime']),stamp(r['exitTime'])
        side = r['direction']
        if (r['num']!=i or r['instrument']!='NQ 06-26' or type(r['qty']) is not int or r['qty']<=0
            or b<a or logs and a<logs[-1][1] or side not in ('Long','Short')):
            raise ValueError('trade grid')
        gross = (r['exitPrice']-r['entryPrice'])*20*r['qty']*(1 if side=='Long' else -1)
        total += gross
        if gross!=money(r['profit']) or total!=money(r['cumProfit']):
            raise ValueError('PnL mismatch')
        logs.append((a,b,side,gross,r['qty']))
    return logs


def describe(rows,period,side,pattern):
    weeks = defaultdict(D)
    minutes = []
    total=peak=dd=D(0)
    for a,b,_,pnl,_ in rows:
        minutes.append((b-a).total_seconds()/60)
        total+=pnl
        peak=max(peak,total)
        dd=max(dd,peak-total)
        weeks[b.isocalendar()[:2]]+=pnl
    return dict(period=period,side=side,n=len(rows),qty_min=min(r[4] for r in rows),qty_max=max(r[4] for r in rows),
                wins=sum(r[3]>0 for r in rows),losses=sum(r[3]<0 for r in rows),
                gross_usd=total,gross_ex5weeks_usd=sum(sorted(weeks.values())[:-5]),
                closed_dd_usd=dd,same_timestamp=minutes.count(0),
                median_minutes=median(minutes),max_minutes=max(minutes),
                entry_min=str(min(r[0].time() for r in rows)),
                entry_max=str(max(r[0].time() for r in rows)),
                grid3=sum(r[0].minute%3==r[0].second==0 for r in rows),
                train_win=pattern['win'],train_loss=pattern['loss'],train_qty=pattern['qty'],
                qty_hits=sum(pattern['qty']==r[4] for r in rows),
                win_hits=sum(r[3]==pattern['win'] for r in rows),
                loss_hits=sum(r[3]==pattern['loss'] for r in rows),
                typical_hits=sum(pattern['qty']==r[4] and r[3] in (pattern['win'],pattern['loss']) for r in rows),
                gross_usd_per_trade=round(total/len(rows),4))


def audit(raw):
    rows = parse(raw)
    train = [r for r in rows if r[0].year==2025]
    pattern = dict(win=Counter(r[3] for r in train if r[3]>0).most_common(1)[0][0],
                   loss=Counter(r[3] for r in train if r[3]<0).most_common(1)[0][0],
                   qty=Counter(r[4] for r in train).most_common(1)[0][0])
    for year in ('all','2025','2026'):
        for side in ('all','Long','Short'):
            part=[r for r in rows if (year=='all' or str(r[0].year)==year)
                  and (side=='all' or r[2]==side)]
            yield describe(part,year,side,pattern)


if __name__=='__main__':
    rows=list(audit(Path(sys.argv[1]).read_bytes()))
    with Path(__file__).with_name('public190.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

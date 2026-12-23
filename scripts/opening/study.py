"""Fixed opening comparisons #2276. Research only."""
from collections import Counter, defaultdict
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

NY = ZoneInfo('America/New_York')
DIGEST = 'd08de9e53be973cb776a8b5e9887fc67da5d9acbfc0a08b5287dae16e3aad642'
DAY = timedelta(days=1)


def epoch(d, h, m=0):
    return int(datetime.combine(d,time(h,m),NY).timestamp())


def roll(d):
    return d.month in (3,6,9,12) and 8 <= d.day <= 22


def costs(sym,entry):
    point = {'NQ':20,'ES':50}[sym]
    return (2*2.50/point*10000/entry, 2*(2.50/point+.25)*10000/entry)


def signals(btc,eth):
    for coin,x,y in [('BTC',btc,eth),('ETH',eth,btc)]:
        for kind,s,limit in [('abs',x,100),('rel',x-y,50)]:
            if abs(s)+1e-9 >= limit:
                yield coin,kind,1 if s>0 else -1


def events(sessions,step):
    dates = sorted(sessions)
    for prev,d in zip(dates, dates[1:]):
        if sessions[prev]!='16:00' or sessions[d]!='16:00':
            continue
        if d.weekday()==0 and d-prev==3*DAY:
            yield 'A',d-DAY,epoch(prev,17),epoch(d-DAY,18),epoch(prev,17),epoch(d-DAY,18)
            yield 'B',d,epoch(prev,17),epoch(d-DAY,18),epoch(prev,16),epoch(d,9,30)
        yield 'C',d,epoch(prev,16),epoch(d,9,30),epoch(prev,16),epoch(d,9,30)


def pnl(rows):
    out = {}
    for label,sign in [('all',0),('long',1),('short',-1)]:
        trades = [r for r in rows if not sign or r['side']==sign]
        out[label+'_n'] = len(trades)
        for k in ('raw','maker','taker','stress'):
            out[label+'_'+k] = mean(t[k] for t in trades) if trades else None
    vals = sorted(r['stress'] for r in rows)
    out['trim'] = mean(vals[:-3]) if len(vals)>3 else None
    out['eligible'] = (min(out['long_n'],out['short_n'])>=30 and
                       min(out['long_stress'],out['short_stress'],out['trim'])>0)
    return out


def write(name, rows):
    with open(name+'.csv','w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})


def analyze(obj):
    sessions = {date.fromisoformat(k):v for k,v in obj['sessions'].items()}
    bars = {k:{int(i):v for i,v in rows.items()} for k,rows in obj.items() if k!='sessions'}
    ledger,summary,counts,observations = [],[],Counter(),[]
    groups = defaultdict(list)
    for step in (15,60):
        start,split = ((date(2026,10,27),date(2026,11,24)) if step==15 else
                       (date(2025,1,1),date(2026,1,1)))
        horizons = (15,30,60,240,1440) if step==15 else (60,240,1440)
        width = step*60
        for sym in ('NQ','ES'):
            prices = bars[sym+str(step)]
            for event,d,u,v,ref,opening in events(sessions,step):
                if d<start:
                    continue
                half = 1 if d<split else 2
                tag = (step,half,sym,event)
                if roll(d) or roll(datetime.fromtimestamp(u,NY).date()):
                    counts[tag+('roll',0)] += 1
                    continue
                first = opening+(1800 if step==60 and event!='A' else 0)
                enter = first+width
                try:
                    btc,eth = [(bars[k][v-900][1]/bars[k][u][0]-1)*10000 for k in ('BTC','ETH')]
                    prior = prices[ref-width][1]
                    gap = (prices[first][0]/prior-1)*10000
                    move = (prices[first][1]/prior-1)*10000
                    entry = prices[enter][0]
                except KeyError:
                    counts[tag+('missing_start',0)] += 1
                    continue
                maker,taker = costs(sym,entry)
                obs = dict(step=step,half=half,sym=sym,event=event,day=d.isoformat(),
                           btc=btc,eth=eth,gap=gap,move=move,entry=entry)
                observations.append(obs)
                counts[tag+('valid_start',0)] += 1
                for horizon in horizons:
                    end = enter+60*horizon
                    finish = datetime.fromtimestamp(end-1,NY).date()
                    if finish>(split-DAY if half==1 else date(2026,12,21)) or roll(finish):
                        counts[tag+('boundary',horizon)] += 1
                        continue
                    if end-width not in prices:
                        counts[tag+('missing_exit',horizon)] += 1
                        continue
                    counts[tag+('available',horizon)] += 1
                    exit_price = prices[end-width][1]
                    change = (exit_price/entry-1)*10000
                    for coin,kind,side in signals(btc,eth):
                        for rule in ('follow','reverse'):
                            if rule=='reverse' and side*move<50:
                                continue
                            sign = side if rule=='follow' else -side
                            raw = sign*change
                            row = dict(**obs,horizon=horizon,coin=coin,kind=kind,rule=rule,
                                       side=sign,exit=exit_price,raw=raw,maker=raw-maker,
                                       taker=raw-taker,stress=raw-2*taker)
                            ledger.append(row)
                            groups[step,sym,event,horizon,coin,kind,rule,half].append(row)
            for event in 'ABC':
                for horizon in horizons:
                    for coin in ('BTC','ETH'):
                        for kind in ('abs','rel'):
                            for rule in ('follow','reverse'):
                                key = (step,sym,event,horizon,coin,kind,rule)
                                both = [pnl(groups[key+(h,)]) for h in (1,2)]
                                for h,result in enumerate(both,1):
                                    summary.append(dict(step=step,sym=sym,event=event,horizon=horizon,
                                        coin=coin,kind=kind,rule=rule,half=h,**result,
                                        passed=all(r['eligible'] for r in both)))
    write('summary',summary)
    write('ledger',ledger)
    write('events',observations)
    write('coverage',[dict(step=s,half=h,sym=k,event=e,state=z,horizon=l,n=n)
                      for (s,h,k,e,z,l),n in sorted(counts.items())])


if __name__ == '__main__':
    raw = Path('opening.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError('input changed')
    analyze(json.loads(raw))

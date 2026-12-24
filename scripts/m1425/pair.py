"""M14.24 #2417. Simultaneous 500-USDT ETH and BTC perpetual legs.

Rank the previous UTC day's open-to-close returns. Enter next day's first
15m open, exit 96 bars later. Charge both fills on both legs, even when
reopening in the same direction. Attribute results to UTC entry date.
No partial trades or access beyond Nov 2026. Correlation uses weekly
Meridian net from M14.17 and excludes split-year weeks in yearly rows.
"""
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from math import isfinite
from pathlib import Path
from statistics import correlation
import csv
import sys
import zipfile

BAR = 900000
DAY = 96*BAR
START = 1735689600000  # 2025-01-01 UTC
END = 1796083200000    # 2026-12-01 UTC (exclusive)
MONTHS = [f'{y}-{m:02}' for y in (2025, 2026) for m in range(1, 13)
          if (y, m)<(2026, 12)]


def rows(root, symbol, kind, month):
    if month not in MONTHS or symbol not in ('BTC', 'ETH'):
        raise ValueError('scope')
    with zipfile.ZipFile(root/f'{symbol}USDT-{kind}-{month}.zip') as z:
        for line in z.read(z.namelist()[0]).decode('utf-8-sig').splitlines():
            if line and line[0].isdigit():
                yield line.split(',')


def load(symbol, raw15, raw25):
    bars, rates = {}, {}
    root = raw15 if symbol=='BTC' else raw25
    previous = None
    for month in MONTHS:
        for r in rows(root, symbol, '15m', month):
            t, op, cl = int(r[0]), float(r[1]), float(r[4])
            if t!=START+len(bars)*BAR or t>=END or not all(0<x<float('inf') for x in (op,cl)):
                raise ValueError('bar sequence or prices')
            bars[t] = op, cl
        for r in rows(raw25, symbol, 'fundingRate', month):
            stamp, interval, rate = int(r[0]), int(r[1]), float(r[2])
            t = stamp//BAR*BAR
            if (not START<=t<END or t%3600000 or interval not in (1,2,4,8)
                    or not isfinite(rate) or (previous is not None and
                    t-previous!=interval*3600000)):
                raise ValueError(f'funding gap or invalid rate {symbol} {t}')
            rates[t] = rate
            previous = t
    if len(bars)*BAR!=END-START or not rates or min(rates)!=START or END-max(rates)>32*BAR:
        raise ValueError('incomplete data')
    return bars, rates


def signal(btc, eth, t):
    relative = eth[t-BAR][1]/eth[t-DAY][0] - btc[t-BAR][1]/btc[t-DAY][0]
    return int(relative>0) - int(relative<0)


def leg(bars, rates, t, side):
    entry = bars[t][0]
    exit_price = bars[t+DAY][0]
    qty = 500/entry
    funding = sum(bars[j][0]*rates[j] for j in range(t+BAR,t+DAY+BAR,BAR) if j in rates)
    return side*qty*(exit_price-entry-funding), qty*(entry+exit_price)


def replay(btc, eth):
    for t in range(START+DAY, END-DAY, DAY):
        direction = signal(btc[0], eth[0], t)
        if not direction:
            continue
        pnl, turnover = leg(*btc, t, -direction)
        p, v = leg(*eth, t, direction)
        dt = datetime.fromtimestamp(t/1000, timezone.utc).date()
        yield dt, pnl+p-.0007*(turnover+v), pnl+p-.0014*(turnover+v)


def summarize(data, ref, period):
    sample = [(dt,n,s) for dt,n,s in data if period=='all' or dt.year==period]
    buckets = defaultdict(float)
    for dt,n,s in sample:
        buckets[dt.strftime('%G-%V')] += n
    # Compare both systems on the same calendar weeks including no-signal weeks.
    comp = {}
    for w in ref:
        mon = datetime.strptime(w+'-1','%G-%V-%u').date()
        if period=='all' or mon.year==(mon+timedelta(days=6)).year==period:
            comp[w] = buckets.get(w,0.)
    loss = [w for w in comp if ref[w]<0]
    values = list(comp.values())
    corr = correlation(values,[ref[w] for w in comp]) if len(set(values))>1 else None
    net = sum(n for _,n,_ in sample)
    return dict(period=period,trades=len(sample),net=round(net,2),
                stress=round(sum(s for _,_,s in sample),2),
                ex5=round(net-sum(sorted(buckets.values(),reverse=True)[:5]),2),
                weeks_compared=len(comp),weekly_corr=round(corr,4) if corr is not None else '',
                meridian_loss_weeks=len(loss),positive_in_loss=sum(comp[w]>0 for w in loss),
                net_in_loss=round(sum(comp[w] for w in loss),2))


if __name__=='__main__':
    raw15,raw25,weeks = map(Path,sys.argv[1:])
    with weeks.open() as f:
        ref = {r['week']:float(r['net']) for r in csv.DictReader(f)}
    if set(ref)!={(datetime(2024,12,30)+timedelta(weeks=i)).strftime('%G-%V') for i in range(101)}:
        raise ValueError('weekly reference')
    data = list(replay(load('BTC',raw15,raw25),load('ETH',raw15,raw25)))
    out = [summarize(data,ref,y) for y in (2025,2026,'all')]
    with open('pair.csv','w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=out[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)

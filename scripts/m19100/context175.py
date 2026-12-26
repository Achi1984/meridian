"""M19.171. Diagnose active ALGO exit weeks by the preceding Monday–Sunday window."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import math
from pathlib import Path
from statistics import mean, median, stdev
import zipfile

import numpy as np
from history import guard
from phase130 import START, STOP, DAY, QUARTER, LABELS, phases
from portfolio120 import monday, WEEK, write
from weeks import weekly, top5

PEERS=('ADA','DOGE','ETH','SOL','XRP')


def turnover(root):
    guard(STOP)
    data={}
    cache=Path(root)/'m193/cache'
    for f in sorted(cache.glob('perp-ALGOUSDT-15m-202[456]-*.zip')):
        raw=f.read_bytes()
        if sha256(raw).hexdigest()!=Path(str(f)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError('ALGO archive checksum')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            with z.open(fn) as src:
                for r in csv.DictReader(io.TextIOWrapper(src,encoding='utf-8-sig')):
                    t=int(r['open_time'])
                    guard(t+QUARTER)
                    volume=float(r['quote_volume'])
                    if (t in data or t%QUARTER or not START<=t<STOP
                            or int(r['close_time'])!=t+QUARTER-1 or not 0<=volume<math.inf):
                        raise ValueError('ALGO quote volume')
                    data[t]=volume
    if len(data)!=(STOP-START)//QUARTER:
        raise ValueError('ALGO coverage')
    return data


def prices(root):
    guard(STOP)
    out={}
    for s in ('BTC',*PEERS):
        folder='m193' if s in ('BTC','ETH') else 'm195transfer'
        with np.load(Path(root)/folder/f'{s}_perp.npz',allow_pickle=False) as z:
            t=z['time']
            guard(int(t.max())+QUARTER)
            if not np.array_equal(t,np.arange(START,STOP,QUARTER)):
                raise ValueError('15m grid')
            a,b=z['open'],z['close']
            if a.shape!=t.shape or b.shape!=t.shape:
                raise ValueError('price grid')
            out[s]={int(ts):(float(x),float(y)) for ts,x,y in zip(t[::96],a[::96],b[95::96])}
    return out


def before(t,market,quotes):
    guard(t)
    if t!=monday(t) or t<START+WEEK or t>=STOP:
        raise ValueError('invalid Monday')
    days=range(t-WEEK,t,DAY)
    log_returns={}
    weekly_returns={}
    for sym in ('BTC',*PEERS):
        candles=[market[sym][day] for day in days]
        if not all(0<a<math.inf and 0<b<math.inf for a,b in candles):
            raise ValueError('invalid daily price')
        log_returns[sym]=[math.log(b/a) for a,b in candles]
        weekly_returns[sym]=candles[-1][1]/candles[0][0]-1
    sigma=stdev((a+b)/2 for a,b in zip(log_returns['BTC'],log_returns['ETH']))
    return dict(prior_btc_pct=100*weekly_returns['BTC'],prior_eth_pct=100*weekly_returns['ETH'],
                prior_daily_vol_pct=100*sigma,prior_positive5=sum(weekly_returns[s]>0 for s in PEERS),
                prior_algo_usdt=math.fsum(quotes[k] for k in range(t-WEEK,t,QUARTER)))


def aggregates(rows):
    for group in ('top5','other'):
        selected=[r for r in rows if r['group']==group]
        if not selected:
            raise ValueError('too few active weeks')
        out=dict(group=group,weeks=len(selected),net_total=math.fsum(r['net'] for r in selected))
        for label in LABELS:
            out[label]=sum(r['phase']==label for r in selected)
        for k in ('net','prior_btc_pct','prior_eth_pct','prior_daily_vol_pct',
                  'prior_positive5','prior_algo_usdt'):
            vals=[r[k] for r in selected]
            out[k+'_mean']=mean(vals)
            out[k+'_median']=median(vals)
        yield out


def run(root,trades):
    guard(STOP)
    results=weekly(trades)
    best=top5(results)
    market,quotes,labels=prices(root),turnover(root),phases(root)
    rows=[]
    for year,w in sorted(results):
        t=int(datetime.fromisocalendar(year,w,1).replace(tzinfo=timezone.utc).timestamp()*1000)
        rows.append(dict(week=f'{year}-W{w:02}',monday_ms=t,
                         group='top5' if (year,w) in best else 'other',
                         net=results[year,w],phase=labels[t],**before(t,market,quotes)))
    summary=list(aggregates(rows))
    write('weeks175.csv',rows)
    write('context175.csv',summary)
    return rows,summary

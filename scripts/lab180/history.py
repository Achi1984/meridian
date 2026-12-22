"""V12.177. Fixed Binance USD-M panel, including 8 days of pre-roll.

A separate execution venue from the OKX forward account. Only fully
verified prices and funding are usable. Missing order flow remains unknown.
The archive digest commits to the sorted URL and SHA-256 pairs.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from basket96 import archive96 as src
from lab175 import depth

DAY=depth.DAY
BAR=depth.BAR
END=src.stamp(12)
FIRST=END-365*DAY
START=FIRST-8*DAY


def month(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m')


def monthly(task):
    symbol,date=task
    files={}
    candles=[]
    buy={}
    settlements=[]
    for kind in ('15m','fundingRate'):
        directory=f'klines/{symbol}/15m' if kind=='15m' else f'fundingRate/{symbol}'
        url=f'{src.BASE}/{directory}/{symbol}-{kind}-{date}.zip'
        for row in src.rows(url,files):
            if kind=='15m':
                t=src.ms(row[0])
                if month(t)!=date:
                    raise ValueError(f'wrong month {symbol} {t}')
                if START<=t<END:
                    bar=src.candle(row)
                    share=float(row[9])/bar['volume']
                    if not 0<=share<=1:
                        raise ValueError(f'taker ratio {symbol} {t}')
                    buy[t]=share
                    candles.append(bar)
            else:
                t,h,r=src.funding(row)
                if month(t)!=date:
                    raise ValueError(f'wrong funding month {symbol} {t}')
                if START<=t<END:
                    settlements.append((t,h,r))
    return candles,buy,settlements,files


def validate(parts,start,end):
    bars,buy,rates,hours,files=[],{},{},{},{}
    for block,fractions,settlements,digests in parts:
        for b in block:
            t=b['time']
            if t!=start+BAR*len(bars) or t not in fractions:
                raise ValueError(f'incomplete or duplicate observation {t}')
            bars.append(b)
        for t,h,r in settlements:
            if t in rates or not start<=t<end:
                raise ValueError(f'invalid settlement {t}')
            rates[t],hours[t]=r,h
        buy.update(fractions)
        files.update(digests)
    if len(bars)*BAR!=end-start:
        raise ValueError('incomplete price panel')
    src.validate_grid(hours,start,end)
    # This study cannot disambiguate a missing print from a cadence change.
    times=sorted(hours)
    for prev,t in zip(times,times[1:]):
        if t-prev != hours[t]*src.HOUR or t-prev > hours[prev]*src.HOUR:
            raise ValueError(f'ambiguous funding transition {prev} -> {t}')
    return bars,buy,rates,files


def daily(task):
    # Bound memory by reducing each day before enqueuing the next result.
    # UTC day boundaries coincide with the order-book aggregation buckets.
    kind,data,hashes,errors=depth.part(task)
    if errors:
        kind,data,hashes,errors=depth.part(task)
    rejected={}
    if kind=='bookDepth':
        day=task[2]
        data=depth.bids(data,rejected)
        for t in range(day+BAR,day+DAY+BAR,BAR):
            if t not in data:
                rejected.setdefault(t,'file_error' if errors else 'no_pair')
    return kind,data,hashes,errors,rejected


def diagnostics(rows,rejected,start,end):
    missing=Counter()
    complete=0
    for t in range(start,end,BAR):
        row=rows[t]
        if row['bid_share'] is None:
            missing[rejected[t]]+=1
        complete+=None not in row.values()
    return dict(expected=(end-start)//BAR,complete=complete,book_missing=dict(missing))


def features(buy,bids,oi,start,end):
    rows={}
    for t in range(start,end,BAR):
        recent=oi.get(t-depth.STEP)
        old=oi.get(t-depth.STEP-BAR)
        change=recent/old-1 if recent and old else None
        rows[t]=dict(buy_share=buy.get(t-BAR),bid_share=bids.get(t),oi_change=change)
    coverage={key:sum(row[key] is not None for row in rows.values()) for key in rows[start]}
    coverage['complete']=sum(None not in row.values() for row in rows.values())
    return rows,coverage


def load(coin):
    if coin not in ('BTC','ETH','SOL'):
        raise ValueError('unsupported symbol')
    symbol=coin+'USDT'
    dates=sorted({month(t) for t in range(START,END,DAY)})
    errors,bids,oi,rejected={},{},{},{}
    with ThreadPoolExecutor(8) as pool:
        bars,buy,rates,files=validate(pool.map(monthly,[(symbol,d) for d in dates]),START,END)
        # One prior UTC day supplies the first book and lagged OI observations.
        tasks=[(symbol,k,t) for t in range(FIRST-DAY,END,DAY) for k in ('metrics','bookDepth')]
        for kind,data,hashes,failed,reasons in pool.map(daily,tasks):
            rejected.update(reasons)
            (bids if kind=='bookDepth' else oi).update(data)
            errors.update(failed)
            if not failed:
                files.update(hashes)
    rows,coverage=features(buy,bids,oi,FIRST,END)
    digest=sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    evidence=dict(exchange='Binance USD-M',symbol=symbol,start=START,test_start=FIRST,
                  end_exclusive=END,bars=len(bars),funding=len(rates),files=len(files),
                  digest=digest,errors=errors,expected=len(rows),coverage=coverage)
    evidence['windows']={str(n):diagnostics(rows,rejected,END-n*DAY,END) for n in (90,180,365)}
    print('V177',coin,coverage,len(errors),'failed days/files',flush=True)
    return bars,rates,rows,evidence

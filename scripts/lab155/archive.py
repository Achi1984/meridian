"""V12.151. Historical ALGOUSDT from checksummed Binance USD-M monthly archives."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from basket96 import archive96 as src

BAR=src.BAR
DAY=24*src.HOUR
END=src.stamp(12)
START=END-367*DAY
SYMBOL='ALGOUSDT'


def month(start):
    date=datetime.fromtimestamp(start/1000,timezone.utc)
    return date.replace(day=1,hour=0,minute=0,second=0,microsecond=0)


def url(dt,kind):
    if kind not in ('15m','fundingRate'):
        raise ValueError('unsupported file')
    folder=f'klines/{SYMBOL}/15m' if kind=='15m' else f'fundingRate/{SYMBOL}'
    return f'{src.BASE}/{folder}/{SYMBOL}-{kind}-{dt:%Y-%m}.zip'


def fetch(dt):
    hashes={}
    bars=[]
    funding=[]
    for row in src.rows(url(dt,'15m'),hashes):
        t=src.ms(row[0])
        if month(t)!=dt:
            raise ValueError(f'wrong month for ALGO candle {t}')
        if START<=t<END:
            bars.append(src.candle(row))
    for row in src.rows(url(dt,'fundingRate'),hashes):
        t,h,rate=src.funding(row)
        if month(t)!=dt:
            raise ValueError(f'wrong month for ALGO settlement {t}')
        if START<=t<END:
            funding.append((t,h,rate))
    return bars,funding,hashes


def combine(parts,start,end):
    bars,rates,intervals,hashes=[],{},{},{}
    for candles,payments,files in parts:
        for b in candles:
            if b['time']!=start+len(bars)*BAR:
                raise ValueError(f"ALGO gap or duplicate candle {b['time']}")
            bars.append(b)
        for t,h,r in payments:
            if t in rates or not start<=t<end:
                raise ValueError(f'ALGO unexpected funding timestamp {t}')
            rates[t],intervals[t]=r,h
        hashes.update(files)
    if len(bars)*BAR!=end-start:
        raise ValueError('ALGO incomplete candles')
    src.validate_grid(intervals,start,end)
    manifest=dict(exchange='Binance USD-M',instrument=SYMBOL,start=start,
                  end_exclusive=end,bars=len(bars),funding=len(rates),
                  intervals_hours=dict(Counter(intervals.values())),sources=hashes)
    return bars,rates,manifest


def load():
    dates=sorted({month(t) for t in range(START,END,DAY)})
    with ThreadPoolExecutor(max_workers=3) as pool:
        return combine(pool.map(fetch,dates),START,END)

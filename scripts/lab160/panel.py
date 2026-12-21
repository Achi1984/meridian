"""Public, checksummed USD-M monthly bars and realized funding."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from basket96 import archive96 as src

DAY=24*src.HOUR
END=src.stamp(12)
START=END-(365+60+5)*DAY
TRIO=('BTC','ICP','ETC')
COINS=TRIO+('ALGO','ETH','SOL','LTC','XRP')


def month(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m')


def part(task):
    coin,date=task
    symbol=coin+'USDT'
    files={}
    def rows(kind):
        folder=f'klines/{symbol}/15m' if kind=='15m' else f'fundingRate/{symbol}'
        return src.rows(f'{src.BASE}/{folder}/{symbol}-{kind}-{date}.zip',files)
    bars=[]
    rates=[]
    for row in rows('15m'):
        t=src.ms(row[0])
        if month(t)!=date:
            raise ValueError(f'{coin} incorrect candle month {t}')
        if START<=t<END:
            bars.append(src.candle(row))
    for row in rows('fundingRate'):
        t,h,r=src.funding(row)
        if month(t)!=date:
            raise ValueError(f'{coin} incorrect funding month {t}')
        if START<=t<END:
            rates.append((t,h,r))
    return bars,rates,files


def validate(coin,parts,start=START,end=END):
    bars,rates,hours,files=[],{},{},{}
    for block,settlements,digests in parts:
        for b in block:
            if b['time']!=start+len(bars)*src.BAR:
                raise ValueError(f"{coin} candle gap at {b['time']}")
            bars.append(b)
        for t,h,r in settlements:
            if t in rates or not start<=t<end:
                raise ValueError(f'{coin} invalid funding {t}')
            rates[t],hours[t]=r,h
        files.update(digests)
    if len(bars)*src.BAR!=end-start:
        raise ValueError(f'{coin} incomplete bars')
    src.validate_grid(hours,start,end)
    return bars,rates,dict(bars=len(bars),funding=len(rates),files=files)


def load():
    dates=sorted({month(t) for t in range(START,END,DAY)})
    panel={}
    with ThreadPoolExecutor(5) as pool:
        for coin in COINS:
            panel[coin]=validate(coin,pool.map(part,[(coin,d) for d in dates]))
            print('verified',coin,len(panel[coin][0]),len(panel[coin][1]),flush=True)
    return panel

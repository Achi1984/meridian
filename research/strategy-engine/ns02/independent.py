"""NS02 #3971 independent fixed-notional backtest. python independent.py /path/to/cache > ref.csv"""
import csv
import hashlib
import sys
from calendar import monthrange
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from zipfile import ZipFile

DAY = 1440
EPOCH = date(1970,1,1)


def windows():
    for y in range(2022,2027):
        for m in range(1,13):
            if (y,m)==(2022,1):
                continue
            py,pm = (y,m-1) if m>1 else (y-1,12)
            last = date(py,pm,monthrange(py,pm)[1])
            for arm,delay in [('turn',0),('control',14)]:
                t0 = ((last-EPOCH).days+delay)*DAY
                yield f'{y}-{m:02}',arm,t0,t0+4*DAY


def archives(root):
    for y in range(2022,2027):
        for m in range(1,13):
            prefix = f'BTCUSDT-1m-{y}-{m:02}'
            daily = (y,m)==(2026,12)
            names = [prefix+f'-{day:02}' for day in [1,2,3,4,14,15,16,17,18]] if daily else [prefix]
            for name in names:
                yield root/(name+'.zip'), 60*(1000000 if y>=2025 else 1000)


def quote(line,step,endpoint):
    fields = line.rstrip().split(b',')
    stamp = int(fields[0])
    if len(fields)!=12 or stamp%step or int(fields[6])!=stamp+step-1:
        raise ValueError(f'bad candle time {stamp}')
    o,h,l,c,v = [D(f.decode()) for f in fields[1:6]]
    if not all(x.is_finite() for x in (o,h,l,c,v)) or not (0<l<=o<=h and l<=c<=h and v>=0):
        raise ValueError(f'bad OHLCV {stamp}')
    if endpoint and (not v or int(fields[8])<1):
        raise ValueError(f'empty fill minute {stamp}')
    return o


def collect(root):
    needed = set()
    ends = set()
    for _,_,a,b in windows():
        span=range(a,b+1)
        if not needed.isdisjoint(span):
            raise ValueError('overlap')
        needed.update(span)
        ends.update([a,b])
    left = needed.copy()
    prices = {}
    for path,step in archives(root):
        expected,name = Path(str(path)+'.CHECKSUM').read_text().split()
        if path.name!=name or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError(str(path))
        with ZipFile(path) as z, z.open(path.stem+'.csv') as stream:
            for line in stream:
                key = int(line.partition(b',')[0])//step
                if key not in needed:
                    continue
                if key not in left:
                    raise ValueError(f'duplicate {key}')
                left.remove(key)
                price = quote(line,step,key in ends)
                if key in ends:
                    prices[key]=price
    if left:
        raise ValueError(f'{len(left)} missing')
    return prices


def net(entry,exit_price,bp):
    qty = D('1000')/entry
    fee = D(bp)/10000
    return qty*(exit_price*(1-fee)-entry*(1+fee))


def rows(prices):
    for month,arm,a,b in windows():
        for bp in (11,33):
            yield month,arm,bp,f'{net(prices[a],prices[b],bp):.12f}'


if __name__=='__main__':
    prices=collect(Path(sys.argv[1]))
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['month','arm','bp','net'])
    writer.writerows(rows(prices))

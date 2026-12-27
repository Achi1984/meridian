"""M20.126–130. UTC spot features keyed by the first millisecond AFTER bar close."""
from array import array
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from math import fsum, isfinite
from pathlib import Path
from zipfile import ZipFile

BAR = 900000
START = 1643414400000    # 2022-01-29 UTC
BASE = 1640995200000     # 2022-01-01 UTC, includes warmup
END = 1796083200000      # 2026-12-01 excluded
LONGS = ('ADA', 'DOGE', 'ETH', 'SOL', 'XRP')


def source(root, symbol, month):
    if month < '2024-01':
        folder = 'm19205'
    elif symbol in ('BTC', 'ETH'):
        folder = 'm193/cache'
    else:
        folder = 'm195transfer/cache'
    return root / folder / f'spot-{symbol}USDT-15m-{month}.zip'


def month_bounds(year, month):
    def epoch(y,m):
        return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
    return epoch(year,month),epoch(year+month//12,month%12+1)


def load(path, start, stop, prices, volumes):
    """Missing archives give gaps. Digest or grid errors abort the replay."""
    if not BASE <= start < stop <= END:
        raise ValueError('outside source window')
    checksum = path.with_suffix('.zip.CHECKSUM')
    if not path.exists() or not checksum.exists():
        return
    raw = path.read_bytes()
    if checksum.read_text().split()[:1] != [sha256(raw).hexdigest()]:
        raise ValueError('checksum '+path.name)
    seen = set()
    with ZipFile(BytesIO(raw)) as z:
        member, = z.namelist()
        for line in z.read(member).splitlines():
            row = line.split(b',')
            a = int(row[0])
            k = 1000 if a>=10**15 else 1
            if not start*k<=a<stop*k or a%(BAR*k) or a in seen:
                raise ValueError('grid or duplicate')
            seen.add(a)
            if int(row[6])+1 != a+BAR*k:
                continue
            c,v = float(row[4]),float(row[5])
            if not 0<c<float('inf') or not 0<=v<float('inf'):
                raise ValueError('bad market record')
            if v>0:
                i=(a//k-BASE)//BAR+1
                prices[i],volumes[i]=c,v


def calculate(asset, btc, volumes, i):
    """At boundary i use the two contiguous trailing hours only."""
    if i<8 or i>=min(len(asset),len(btc),len(volumes)):
        return None
    if not all(0<asset[j]<float('inf') for j in range(i-8,i+1)):
        return None
    if not all(0<btc[j]<float('inf') for j in range(i-4,i+1)):
        return None
    if not all(0<volumes[j]<float('inf') for j in range(i-7,i+1)):
        return None
    last=asset[i]/asset[i-4]-1
    prev=asset[i-4]/asset[i-8]-1
    market=btc[i]/btc[i-4]-1
    ratio=fsum(volumes[i-3:i+1])/fsum(volumes[i-7:i-3])
    values=(last,last-prev,market,last-market,ratio)
    return values if all(map(isfinite,values)) else None


def build(root):
    root=Path(root)
    n=(END-BASE)//BAR+1
    prices,volumes={},{}
    for symbol in (*LONGS,'BTC'):
        prices[symbol]=array('d',[0.])*n
        volumes[symbol]=array('d',[0.])*n
        for year in range(2022,2027):
            for m in range(1,13):
                if (year,m)>(2026,11):
                    break
                path=source(root,symbol,f'{year}-{m:02}')
                load(path,*month_bounds(year,m),prices[symbol],volumes[symbol])

    def lookup(symbol,ts_ms):
        if type(ts_ms) is not int or not START<=ts_ms<END:
            raise ValueError('timestamp locked or invalid')
        if symbol not in LONGS:
            raise ValueError('not a rotation long')
        return calculate(prices[symbol],prices['BTC'],volumes[symbol],(ts_ms-BASE)//BAR)
    return lookup

"""Checked Binance spot USDT 15m candles, Dec 2021 through Nov 2026 inclusive."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime,timezone
from hashlib import sha256
import io
import math
from pathlib import Path
import subprocess
import zipfile

from history import guard,M

SYMBOLS=('BTC','ETH','SOL','ADA','DOGE','XRP')
MONTHS=('2021-12',)+tuple(f'{y}-{m:02}' for y in range(2022,2027) for m in range(1,13)
                            if (y,m)<(2026,12))
START=1638316800000
END=1796083200000
STEP=15*M
BLOCK=16*STEP


def source(root,symbol,month):
    guard(END)
    if symbol not in SYMBOLS or month not in MONTHS:
        raise ValueError('outside panel')
    pair=symbol+'USDT'
    name=f'{pair}-15m-{month}.zip'
    for folder in ('m193/cache','m195transfer/cache','m19205'):
        path=Path(root)/folder/('spot-'+name)
        if path.is_file() and path.with_suffix('.zip.CHECKSUM').is_file():
            break
    return path,f'https://data.binance.vision/data/spot/monthly/klines/{pair}/15m/{name}'


def checked(path):
    guard(END)
    raw=path.read_bytes()
    if [sha256(raw).hexdigest()]!=path.with_suffix('.zip.CHECKSUM').read_text().split()[:1]:
        raise ValueError('invalid checksum '+path.name)
    return raw


PATCHES={'2021-12-24':(1640318400000,), '2023-03-24':(1679644800000,1679659200000)}


def supplement(root,symbol,day):
    if symbol not in SYMBOLS or day not in PATCHES:
        raise ValueError('unknown supplement')
    pair=symbol+'USDT'
    name=f'{pair}-4h-{day}.zip'
    return Path(root)/'m19205'/('spot-'+name),f'https://data.binance.vision/data/spot/daily/klines/{pair}/4h/{name}'


def acquire(root=Path('/tmp')):
    guard(END)
    (Path(root)/'m19205').mkdir(parents=True,exist_ok=True)
    jobs=[]
    paths=[]
    for symbol in SYMBOLS:
        for path,url in ([source(root,symbol,m) for m in MONTHS]+[supplement(root,symbol,d) for d in PATCHES]):
            paths.append(path)
            for ext in ('','.CHECKSUM'):
                f=path.with_name(path.name+ext)
                if not f.exists():
                    jobs.append((f,url+ext))
    def fetch(args):
        guard(END)
        f,url=args
        r=subprocess.run(['curl','-fsSL','--retry','2','--max-time','25',url],capture_output=True)
        if r.returncode:
            print('missing',f.name,r.stderr[-90:],flush=True)
            return
        f.write_bytes(r.stdout)
    print('requests',len(jobs),flush=True)
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(fetch,jobs))
    for f in paths:
        checked(f)
    print('verified',len(paths))


def _parse(row):
    raw=int(row[0])
    factor=1000 if raw>=10**15 else 1
    t=raw//factor
    guard(t+STEP)
    o,h,l,c,v=map(float,row[1:6])
    close=int(row[6])
    special=t in (1640321100000,1679661000000) and raw<=close<(t+STEP+1000)*factor
    if (raw%factor or t%STEP or not START<=t<END or (close!=(t+STEP)*factor-1 and not special)
            or not 0<l<=min(o,c)<=max(o,c)<=h<math.inf or not 0<=v<math.inf):
        raise ValueError(('invalid spot candle',row))
    return t,(o,h,l,c,v)


def candles(root,symbol):
    guard(END)
    data={}
    for month in MONTHS:
        path,_=source(root,symbol,month)
        with zipfile.ZipFile(io.BytesIO(checked(path))) as z:
            fn,=z.namelist()
            with z.open(fn) as raw:
                for row in csv.reader(io.TextIOWrapper(raw,encoding='utf-8-sig')):
                    if row[0]=='open_time':
                        continue
                    t,b=_parse(row)
                    if t in data:
                        raise ValueError('duplicate candle')
                    data[t]=b
    return data


def aggregate(data,start=START,stop=END):
    guard(stop)
    if start%BLOCK or stop%BLOCK or not START<=start<stop<=END:
        raise ValueError('invalid window')
    opens={t:data[t][0] for t in range(start,stop,STEP) if t in data and data[t][4]>0}
    bars={}
    for t in range(start,stop,BLOCK):
        slots=range(t,t+BLOCK,STEP)
        if not all(u in data for u in slots):
            continue
        traded=[data[u] for u in slots if data[u][4]>0]
        if traded:
            bars[t]=(traded[0][0],max(r[1] for r in traded),min(r[2] for r in traded),traded[-1][3])
    return bars,opens


def build(root,symbol):
    bars,opens=aggregate(candles(root,symbol))
    # Exchange-native bars only for the Dec 2021 irregular close and
    # March 2023 trading interruption. Never fill gaps in executable opens.
    for day,slots in PATCHES.items():
        path,_=supplement(root,symbol,day)
        replacement={}
        with zipfile.ZipFile(io.BytesIO(checked(path))) as z:
            fn,=z.namelist()
            with z.open(fn) as raw:
                for row in csv.reader(io.TextIOWrapper(raw,encoding='utf-8-sig')):
                    if row[0]=='open_time':
                        continue
                    t=int(row[0])
                    guard(t+BLOCK)
                    if t not in slots:
                        continue
                    o,h,l,c,v=map(float,row[1:6])
                    if (t in replacement or int(row[6])!=t+BLOCK-1 or
                        not 0<l<=min(o,c)<=max(o,c)<=h<math.inf or not 0<v<math.inf):
                        raise ValueError('invalid official 4h supplement')
                    replacement[t]=(o,h,l,c)
        if set(replacement)!=set(slots):
            raise ValueError('missing official 4h supplement')
        bars.update(replacement)
    if sorted(bars)!=list(range(START,END,BLOCK)):
        raise ValueError('4h gaps')
    return dict(sorted(bars.items())),opens

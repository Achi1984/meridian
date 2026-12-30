"""Public Binance USD-M daily data. Only prior timestamps enter a decision.

Checksums and single-member ZIP bounds as in archive96, with fast failure
for unavailable historical datasets. Interpret naive archive times as UTC.
No reconstruction of a queue, liquidation amounts or OKX order-book state.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime,timezone
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO,TextIOWrapper
from math import isfinite
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from basket96 import archive96 as src

BAR=src.BAR
DAY=24*src.HOUR
STEP=300000
BASE=src.BASE.rsplit('/',1)[0]+'/daily'
RULE=('Binance USD-M als externes Signal. Letztes gemeinsames −1/+1-%-Band vor Einstieg '
      '(Bid/Ask nach Vorzeichen, höchstens 90 s alt, beide Seiten aktiv), Anteil der Taker-Käufe '
      'in der abgeschlossenen Viertelstunde, OI-Änderung von −20 bis −5 Minuten. Lücken bleiben offen.')


def url(symbol,kind,day):
    date=datetime.fromtimestamp(day/1000,timezone.utc).strftime('%Y-%m-%d')
    path='klines/'+symbol+'/15m' if kind=='15m' else kind+'/'+symbol
    return f'{BASE}/{path}/{symbol}-{kind}-{date}.zip'


def fetch(path):
    for attempt in range(2):
        try:
            with urlopen(Request(path,headers={'User-Agent':'Meridian-Archive/1.0'}),timeout=12) as res:
                raw=res.read(8000001)
            if not 0<len(raw)<=8000000:
                raise ValueError('archive size')
            return raw
        except (OSError,HTTPException) as e:
            if attempt or isinstance(e,HTTPError) and e.code in (403,404,410):
                raise
            time.sleep(1)


def archive(path,hashes):
    expected=fetch(path+'.CHECKSUM').decode().strip().split()
    payload=fetch(path)
    digest=sha256(payload).hexdigest()
    if not expected or expected[0].lower()!=digest:
        raise ValueError('checksum')
    with zipfile.ZipFile(BytesIO(payload)) as z:
        members=z.infolist()
        if len(members)!=1 or not members[0].filename.endswith('.csv') or members[0].file_size>16000000:
            raise ValueError('ZIP member')
        hashes[path]=digest
        with z.open(members[0]) as stream:
            yield from csv.reader(TextIOWrapper(stream,encoding='utf-8-sig',newline=''))


def stamp(value):
    if value.isdigit():
        return src.ms(value)
    dt=datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt=dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp()*1000)


def parse(kind,symbol,day,rows):
    data={}
    for i,r in enumerate(rows):
        if not i and r[0].lower() in ('timestamp','create_time','open_time'):
            continue
        if kind=='bookDepth' and abs(float(r[1]))!=1:
            continue
        t=stamp(r[0])
        if not day<=t<day+DAY:
            continue
        if kind=='15m':
            bar=src.candle(r)
            value=float(r[9])/bar['volume']
            if not 0<=value<=1:
                raise ValueError('taker fraction')
            key=t
        elif kind=='metrics':
            if r[1]!=symbol or t%STEP:
                raise ValueError('OI identity or timestamp')
            value=float(r[2])
            if not isfinite(value) or value<=0:
                continue
            key=t
        else:
            qty,total=float(r[2]),float(r[3])
            if not (0<qty<float('inf') and 0<total<float('inf')):
                continue
            value=(qty,total)
            key=(t,int(float(r[1])))
        if key in data:
            raise ValueError('duplicate observation')
        data[key]=value
    if not data:
        raise ValueError('no observations')
    return data


def part(task):
    symbol,kind,day=task
    path=url(symbol,kind,day)
    hashes={}
    try:
        rows=archive(path,hashes)
        if kind=='liquidationSnapshot':
            result={'csv_rows_including_header':sum(1 for _ in rows)}
        else:
            result=parse(kind,symbol,day,rows)
        return kind,result,hashes,{}
    except (OSError,HTTPException,ValueError,ArithmeticError,IndexError,csv.Error,zipfile.BadZipFile) as e:
        return kind,{},hashes,{path:type(e).__name__+' '+str(e)[:140]}


def bids(depth, rejected=None):
    # Reject static bands (binance-public-data issue 496) using only
    # observations inside each preceding 15m interval, never a future day.
    intervals={}
    for (t,side),bid in depth.items():
        if side==-1 and (t,1) in depth:
            ask=depth[t,1]
            intervals.setdefault(t-t%BAR+BAR,[]).append((t,bid,ask))
    result={}
    for decision,rows in intervals.items():
        rows.sort()
        t,bid,ask=rows[-1]
        reason=None
        if decision-t>90000:
            reason='stale'
        elif len(rows)<10:
            reason='sparse'
        elif min(len({x[i] for x in rows}) for i in (1,2))<5:
            reason='static'
        elif not 1<=((ask[1]/ask[0])/(bid[1]/bid[0]))<=1.021:
            reason='spread'
        if reason:
            if rejected is not None:
                rejected[decision]=reason
            continue
        result[decision]=bid[1]/(bid[1]+ask[1])
    return result


def load(coin,start,end):
    if coin not in ('BTC','ETH','SOL') or start%BAR or end%BAR or start>=end:
        raise ValueError('market or time grid')
    symbol=coin+'USDT'
    data={k:{} for k in ('15m','metrics','bookDepth','liquidationSnapshot')}
    tasks=[(symbol,k,day) for day in range((start-20*60000)//DAY*DAY,end,DAY)
           for k in ('15m','metrics','bookDepth')]
    tasks.append((symbol,'liquidationSnapshot',(end-1)//DAY*DAY))
    errors,hashes={},{}
    with ThreadPoolExecutor(4) as pool:
        for kind,values,digests,failed in pool.map(part,tasks):
            data[kind].update(values)
            hashes.update(digests)
            errors.update(failed)
    books=bids(data['bookDepth'])
    oi=data['metrics']
    by_time={}
    for t in range(start,end,BAR):
        recent,prior=oi.get(t-STEP),oi.get(t-STEP-BAR)
        change=recent/prior-1 if recent and prior else None
        by_time[t]=dict(bid_share=books.get(t),buy_share=data['15m'].get(t-BAR),oi_change=change)
    coverage={key:sum(row[key] is not None for row in by_time.values()) for key in by_time[start]}
    return by_time,dict(coverage=coverage,expected=len(by_time),errors=errors,files=hashes,
                        liquidation_probe=data['liquidationSnapshot'],rule=RULE)

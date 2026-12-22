"""Fetch the independent V12.95 panel: python3 archive96.py <new-directory>.

Binance USD-M USDT perpetuals, monthly public 15m candles and historical
settlements, not OKX fills. May 30–31 warms up the six complete UTC months
June through November 2026. Never interpolate missing bars or settlements.
Only use a successfully completed download with manifest.json. Files are
verified against the publisher's SHA-256 sidecars. Keep the manifest with
the report because the publisher may revise archives.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json
from math import isfinite
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen
import zipfile

BASE = 'https://data.binance.vision/data/futures/um/monthly'
COINS = ('BTC','ALGO','ICP','ENA','LTC','ETC')
BAR = 900_000
HOUR = 4*BAR


def stamp(month,day=1):
    return int(datetime(2026,month,day,tzinfo=timezone.utc).timestamp()*1000)


START, TEST, END = stamp(5,30), stamp(6), stamp(12)


def download(url):
    for attempt in range(4):
        try:
            req = Request(url,headers={'User-Agent':'Meridian-Archive/1.0'})
            with urlopen(req, timeout=20) as response:
                payload = response.read(8_000_001)
            if not 0 < len(payload) <= 8_000_000:
                raise ValueError('archive length')
            return payload
        except (OSError,ValueError) as exc:
            if attempt==3:
                raise RuntimeError(f'unavailable {url}: {exc}') from exc
            time.sleep(2**attempt)


def source(symbol,month,kind):
    segment = 'klines/'+symbol+'/15m' if kind=='15m' else 'fundingRate/'+symbol
    name = f'{symbol}-{kind}-2026-{month:02d}.zip'
    return f'{BASE}/{segment}/{name}'


def rows(url,files):
    expected = download(url+'.CHECKSUM').decode().strip().split()
    data = download(url)
    digest = sha256(data).hexdigest()
    if not expected or expected[0].lower()!=digest:
        raise ValueError('SHA-256 mismatch '+url)
    files[url] = digest
    with zipfile.ZipFile(BytesIO(data)) as archive:
        members = archive.infolist()
        if (len(members)!=1 or not members[0].filename.endswith('.csv')
                or members[0].file_size>16_000_000):
            raise ValueError('unexpected archive '+url)
        with archive.open(members[0]) as src:
            for n,row in enumerate(csv.reader(TextIOWrapper(src,encoding='utf-8-sig',newline=''))):
                if n==0 and row[0].lower() in ('open_time','calc_time','funding_time'):
                    continue
                yield row


def ms(t):
    t = int(t)
    return t//1000 if t>=10**15 else t


def candle(row):
    t = ms(row[0])
    o,h,l,c,v = map(float,row[1:6])
    if (t%BAR or ms(row[6])!=t+BAR-1 or
            not all(isfinite(a) for a in (o,h,l,c,v)) or
            not (0<l<=min(o,c)<=max(o,c)<=h and v>0)):
        raise ValueError('invalid candle '+str(t))
    return dict(time=t,open=o,high=h,low=l,close=c,volume=v)


def funding(row):
    # The exchange sometimes records settlement processing milliseconds
    # after the nominal hour. The simulation credits the nominal timestamp.
    actual = ms(row[0])
    t = (actual+HOUR//2)//HOUR*HOUR
    hours, rate = float(row[1]),float(row[2])
    if (abs(t-actual)>60_000 or hours not in (1,2,4,8)
            or not isfinite(rate) or abs(rate)>=1):
        raise ValueError('invalid funding '+str(actual))
    return t,int(hours),rate


def market(coin):
    symbol = coin+'USDT'
    files,bars,rates,intervals = {},[],{},{}
    for month in range(5,12):
        lo,hi = stamp(month),stamp(month+1)
        for row in rows(source(symbol,month,'15m'),files):
            t = ms(row[0])
            if not lo<=t<hi:
                raise ValueError(f'{coin} candle outside source month {t}')
            if t<START:
                continue
            if t!=START+len(bars)*BAR:
                raise ValueError(f'{coin} candle gap or duplicate at {t}')
            bars.append(candle(row))
        for row in rows(source(symbol,month,'fundingRate'),files):
            t,h,r = funding(row)
            if not lo<=t<hi:
                raise ValueError(f'{coin} funding outside source month {t}')
            if t<START:
                continue
            if t in rates:
                raise ValueError(f'{coin} duplicate settlement {t}')
            rates[t],intervals[t] = r,h
    if len(bars)!=(END-START)//BAR:
        raise ValueError(coin+' incomplete candles')
    for a,b in zip(sorted(intervals),sorted(intervals)[1:]):
        if intervals[a]!=intervals[b] or (b-a)!=intervals[b]*HOUR:
            print(coin,'cadence',a,intervals[a],b,intervals[b],(b-a)/HOUR,flush=True)
    excluded=[]
    if coin=='ENA' and 1782273600000 not in intervals:
        # Single documented gap. Reconcile against public exchange settlements
        # only when matching neighbours establish the identity and times.
        t=1782273600000
        if intervals.get(t-4*HOUR)!=4 or intervals.get(t+4*HOUR)!=4:
            raise ValueError('unexpected ENA cadence')
        url=f'https://fapi.binance.com/fapi/v1/fundingRate?symbol=ENAUSDT&startTime={t-4*HOUR}&endTime={t+4*HOUR+60000}&limit=10'
        try:
            raw=download(url)
            data=json.loads(raw)
            if not isinstance(data,list) or len(data)!=3:
                raise ValueError('no matching triple')
            for pos,row in enumerate(data):
                at,h,value=funding([row['fundingTime'],4,row['fundingRate']])
                if row['symbol']!=symbol or at!=t+(pos-1)*4*HOUR or (at!=t and value!=rates[at]):
                    raise ValueError('settlement mismatch')
            rates[t]=float(data[1]['fundingRate'])
            files[url]=sha256(raw).hexdigest()
            print('Funding confirmed by API',t,flush=True)
        except (ValueError,RuntimeError,KeyError,TypeError):
            excluded.append(t)
            print('Quarantine all ENA entries crossing',t,flush=True)
        intervals[t]=4  # validate all OTHER scheduled points, never add a zero rate
    validate_grid(intervals,START,END)
    print(coin,len(bars),'bars',len(rates),'funding events',flush=True)
    return dict(bars=bars,rates=rates),dict(sources=files,bars=len(bars),funding=len(rates),excluded=excluded)


def validate_grid(intervals,start,end):
    if start not in intervals:
        raise ValueError('missing opening settlement')
    last = start
    for t in sorted(intervals)[1:]:
        # At a changeover a boundary print can already quote the next
        # interval. Accept the old grid only at a shared boundary.
        transition = (intervals[last]!=intervals[t] and t-last==intervals[last]*HOUR
                      and t%(max(intervals[last],intervals[t])*HOUR)==0)
        if t-last!=intervals[t]*HOUR and not transition:
            raise ValueError('funding gap or ambiguous transition '+str(t))
        last = t
    if last+intervals[last]*HOUR!=end:
        raise ValueError('missing final settlement')


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError('use a fresh archive directory')
    manifest = dict(exchange='Binance USD-M',start=START,test_start=TEST,
                    end_exclusive=END,markets={})
    with ThreadPoolExecutor(max_workers=3) as pool:
        for coin,(data,meta) in zip(COINS,pool.map(market,COINS)):
            raw = json.dumps(data,allow_nan=False,separators=(',',':')).encode()
            (folder/(coin+'.json')).write_bytes(raw)
            manifest['markets'][coin] = dict(**meta,sha256=sha256(raw).hexdigest())
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(sys.argv[1])

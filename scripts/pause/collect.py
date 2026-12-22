"""Public historical data collection, no live trading interfaces."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo
import csv
import hashlib
import io
import json
from pathlib import Path
import time
import urllib.request
import zipfile

NY=ZoneInfo('America/New_York')


def zipped(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen('https://data.binance.vision/data/'+url,timeout=10) as res:
                archive=zipfile.ZipFile(io.BytesIO(res.read()))
                return archive.read(archive.namelist()[0]).decode('utf-8-sig')
        except Exception as exc:
            if attempt==2:
                print(url,str(exc)[:65])
                return ''
            time.sleep(.6)


def spot(item):
    sym,stamp=item
    freq='monthly' if len(stamp)==7 else 'daily'
    raw=zipped(f'spot/{freq}/klines/{sym}/15m/{sym}-15m-{stamp}.zip')
    rows={}
    for r in csv.reader(io.StringIO(raw)):
        if r and r[0].isdigit():
            t=int(r[0])
            rows[t//(1000000 if t>10**14 else 1000)] = [float(r[1]),float(r[4]),float(r[7])]
    return sym,rows


def interest(item):
    sym,start=item
    stamp=datetime.fromtimestamp(start,timezone.utc).date().isoformat()
    raw=zipped(f'futures/um/daily/metrics/{sym}/{sym}-metrics-{stamp}.zip')
    obs={}
    for r in csv.DictReader(io.StringIO(raw)):
        t=int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())
        if r['sum_open_interest'] and float(r['sum_open_interest'])>0:
            obs[t]=float(r['sum_open_interest'])
    return sym,start,[max(((t,v) for t,v in obs.items() if 0<=cut-t<=1800),default=None)
                      for cut in (start,start+2700)]


def collect():
    symbols=['BTCUSDT','ETHUSDT']
    starts=[]
    d=date(2024,6,21)
    while d<=date(2026,10,9):
        if d.weekday()<4:
            starts.append(int(datetime(d.year,d.month,d.day,17,tzinfo=NY).timestamp()))
        d+=timedelta(days=1)
    stamps=sorted({datetime.fromtimestamp(t,NY).strftime('%Y-%m') for t in starts})
    data={s:{} for s in symbols}
    with ThreadPoolExecutor(max_workers=5) as pool:
        for s,bars in pool.map(spot,[(s,m) for s in symbols for m in stamps]):
            data[s].update(bars)
        out={s:{} for s in symbols}
        for s,t,oi in pool.map(interest,[(s,t) for s in symbols for t in starts]):
            out[s][t]=[[data[s].get(t+i*900) for i in range(3)],oi]
    Path('crypto.json').write_text(json.dumps(out,allow_nan=False))


if __name__=='__main__':
    collect()

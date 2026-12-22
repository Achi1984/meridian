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


def month(item):
    sym,m=item
    base='futures/um/monthly/'
    bars=zipped(base+f'klines/{sym}/1m/{sym}-1m-{m}.zip')
    prices={int(r[0])//1000:float(r[1]) for r in csv.reader(io.StringIO(bars))
            if r and r[0].isdigit()}
    raw=zipped(base+f'fundingRate/{sym}/{sym}-fundingRate-{m}.zip')
    fund=sorted((int(r[0])//1000,int(r[1]),float(r[2])) for r in csv.reader(io.StringIO(raw))
                if r and r[0].isdigit())
    return sym,prices,fund


def collect():
    times={}
    for r in csv.DictReader(open(Path(__file__).with_name('nq.csv'))):
        if abs(float(r['move']))>=10:
            times[r['day']]=int(datetime.fromisoformat(r['day']+'T18:16').replace(tzinfo=NY).timestamp())
    months=sorted({datetime.fromtimestamp(t+h,timezone.utc).strftime('%Y-%m')
                   for t in times.values() for h in (-86400,0,86400)})
    coins=['BTCUSDT','ETHUSDT']
    px={s:{} for s in coins}
    rates={s:[] for s in coins}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for s,bars,fund in pool.map(month,[(s,m) for s in coins for m in months]):
            px[s].update({k:bars[k] for t in times.values() for k in (t,t+3600) if k in bars})
            rates[s].extend(fund)
    out={}
    for sym in coins:
        out[sym]={}
        for day,t in times.items():
            around=[r for r in rates[sym] if t-86400<=r[0]<=t+90000]
            out[sym][day]=[t,px[sym].get(t),px[sym].get(t+3600),around]
    Path('perps.json').write_text(json.dumps(out,allow_nan=False))


if __name__=='__main__':
    collect()

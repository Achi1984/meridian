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


HERE=Path(__file__).parent

def stamp(r):
    clock='14:00' if r['kind']=='FED' else '08:30'
    return int(datetime.fromisoformat(r['day']+'T'+clock).replace(tzinfo=NY).timestamp())


def rates(item):
    s,m=item
    raw=zipped(f'futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip')
    return s,[(int(r[0])//1000,int(r[1]),float(r[2])) for r in csv.reader(io.StringIO(raw))
               if r and r[0].isdigit()]


def daily(item):
    s,d,folder=item
    raw=zipped(f'futures/um/daily/{folder}/{s}/1m/{s}-1m-{d}.zip')
    rows={int(r[0])//1000:[float(r[1]),float(r[4])] for r in csv.reader(io.StringIO(raw))
          if r and r[0].isdigit() and (folder!='klines' or float(r[5])>0)}
    return s,d,folder,rows


def settlements(t,history,marks):
    prev=[r for r in history if r[0]<=t]
    after=[r for r in history if r[0]>t+301*60]
    if not prev or not after:
        return None
    around=[r for r in history if prev[-1][0]<=r[0]<=after[0][0]]
    if any(b[0]-a[0]!=b[1]*3600 for a,b in zip(around,around[1:])):
        return None
    return [[(k-t)/60,rate,marks.get(k,[None])[0]] for k,_,rate in around[1:-1]]


def crypto():
    events=list(csv.DictReader((HERE/'calendar.csv').open()))
    coins=['BTCUSDT','ETHUSDT']
    months=sorted({(date.fromisoformat(r['day'])+timedelta(days=i)).isoformat()[:7]
                   for r in events for i in (-1,0,1)})
    history={s:[] for s in coins}
    cache={}
    with ThreadPoolExecutor(max_workers=5) as pool:
        for s,rows in pool.map(rates,[(s,m) for s in coins for m in months if m<'2026-12']):
            history[s].extend(rows)
        jobs=set()
        for r in events:
            t=stamp(r)
            for s in coins:
                for v in (t-60,t+301*60):
                    jobs.add((s,datetime.fromtimestamp(v,timezone.utc).date().isoformat(),'klines'))
                for k,_,_ in history[s]:
                    if t<k<=t+301*60:
                        jobs.add((s,datetime.fromtimestamp(k,timezone.utc).date().isoformat(),'markPriceKlines'))
        for s,d,f,rows in pool.map(daily,sorted(jobs)):
            cache[s,d,f]=rows
    out=[]
    for r in events:
        t=stamp(r)
        for s in coins:
            bars,marks={},{}
            for v in (t-60,t+301*60):
                d=datetime.fromtimestamp(v,timezone.utc).date().isoformat()
                bars.update(cache[s,d,'klines'])
                marks.update(cache.get((s,d,'markPriceKlines'),{}))
            out.append(dict(**r,market=s[:3],bars=[bars.get(t+i*60) for i in range(-1,302)],
                            funding=settlements(t,history[s],marks)))
    Path('crypto.json').write_text(json.dumps(out,allow_nan=False))


if __name__=='__main__':
    crypto()

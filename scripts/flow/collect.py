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
            with urllib.request.urlopen('https://data.binance.vision/data/'+url,timeout=30) as res:
                archive=zipfile.ZipFile(io.BytesIO(res.read()))
                return archive.read(archive.namelist()[0]).decode('utf-8-sig')
        except Exception as exc:
            if getattr(exc,"code",0)==404: return ""
            if attempt==2:
                print(url,str(exc)[:65])
                return ''
            time.sleep(.6)


import sys
import calendar

def get(kind,month):
    freq='1m/' if 'klines' in kind.lower() else ''
    spec='1m-' if freq else 'fundingRate-'
    raw=zipped(f'futures/um/monthly/{kind}/{coin}/{freq}{coin}-{spec}{month}.zip')
    if not raw:
        raise ValueError((coin,kind,month))
    return csv.reader(io.StringIO(raw))

def prices(month):
    raw=get('klines',month)
    bars={int(r[0])//1000:(float(r[1]),float(r[4])) for r in raw if r and r[0].isdigit() and float(r[5])>0}
    marks={int(r[0])//1000:float(r[1]) for r in get('markPriceKlines',month) if r and r[0].isdigit() and int(r[0])%3600000==0}
    return bars,marks

def fetch(item):
    day,t=item
    out={}
    for kind in ['metrics','bookDepth','liquidationSnapshot']:
        raw=zipped(f'futures/um/daily/{kind}/{coin}/{coin}-{kind}-{day}.zip')
        if not raw:
            out[kind]=None
            continue
        rows=csv.reader(io.StringIO(raw))
        header=next(rows)
        if kind=='liquidationSnapshot':
            sample=[r for r in rows if r and r[0].isdigit() and t<=int(r[0])/1000<t+900]
            out[kind]=[header,sample]
        else:
            times={}
            for r in rows:
                if not r: continue
                stamp=int(datetime.fromisoformat(r[0]).replace(tzinfo=timezone.utc).timestamp())
                if t-600<=stamp<t+900:
                    times.setdefault(stamp,[]).append(r)
            out[kind]=[header,[times.get(max((x for x in times if x<v),default=0),[]) for v in (t,t+900)]]
    return day,out

def run(i):
    global coin
    coin=['BTCUSDT','ETHUSDT'][i%2]
    years=[2023,2024] if i<2 else [2025,2026]
    months=[f'{y}-{m:02}' for y in years for m in range(1,13) if (y,m)<=(2026,11)]
    rates=[]
    for month in [str(years[0]-1)+'-12']+months:
        rates.extend([int(r[0])//1000,int(r[1]),float(r[2])] for r in get('fundingRate',month) if r and r[0].isdigit())
    if years[-1]!=2026:
        rates.extend([int(r[0])//1000,int(r[1]),float(r[2])] for r in get('fundingRate',str(years[-1]+1)+'-01') if r and r[0].isdigit())
    rates.sort()
    candidates=[]
    audit=[]
    current=prices(months[0])
    for j,m in enumerate(months):
        year,month=map(int,m.split('-'))
        following=prices(months[j+1]) if j+1<len(months) else (prices(str(year+1)+'-01') if year!=2026 else ({},{}))
        bars=current[0]|following[0]
        marks=current[1]|following[1]
        current=following
        for n in range(1,calendar.monthrange(year,month)[1]+1):
            d=f'{m}-{n:02}'
            if d>'2026-11-29': break
            t=int(datetime.fromisoformat(d+'T08:30').replace(tzinfo=NY).timestamp())
            missing=next((k for k in range(1457) if t+60*k not in bars),None)
            if missing is not None and missing<=16:
                audit.append([d,'missing',missing])
                continue
            change=bars[t+840][1]/bars[t][0]-1
            audit.append([d,change,missing])
            if abs(change)<.003: continue
            a=max(k for k,r in enumerate(rates) if r[0]<t+900)
            funding=[[u,h,r,marks.get(u)] for u,h,r in rates[a:a+6]]
            px=[bars.get(t+60*k,[None])[0] for k in (0,16,31,76,256,1456)]
            candidates.append(dict(day=d,t=t,coin=coin,change=change,missing=missing,px=px,funding=funding))
        print(coin,m,len(candidates),flush=True)
    with ThreadPoolExecutor(5) as pool:
        info=dict(pool.map(fetch,[(r['day'],r['t']) for r in candidates]))
    for r in candidates: r.update(info[r['day']])
    Path(f'data{i}.json').write_text(json.dumps([audit,candidates],separators=(',',':')))

if __name__=='__main__':
    run(int(sys.argv[1]))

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


def metrics(item):
    sym,cut=item
    stamp=datetime.fromtimestamp(cut,timezone.utc).date().isoformat()
    raw=zipped(f'futures/um/daily/metrics/{sym}/{sym}-metrics-{stamp}.zip')
    obs=[]
    for r in csv.DictReader(io.StringIO(raw)):
        t=int(datetime.fromisoformat(r['create_time']).replace(tzinfo=timezone.utc).timestamp())
        if 0<=cut-t<=1800 and r['sum_open_interest'] and float(r['sum_open_interest'])>0:
            obs.append([t,float(r['sum_open_interest'])])
    return sym,cut,max(obs,default=None)


def main():
    import yfinance as yf
    import exchange_calendars as xc
    cal=xc.get_calendar('XNYS',start='2020-12-01',end='2026-12-23')
    sessions={str(d.date()):cal.session_close(d).tz_convert('America/New_York').strftime('%H:%M')
              for d in cal.sessions_in_range('2021-01-01','2026-12-21')}
    obj={'sessions':sessions}
    for ticker in ('NQ=F','ES=F','QQQ','SPY'):
        for attempt in range(3):
            try:
                df=yf.Ticker(ticker).history(start='2021-01-01',end='2026-12-22',interval='1d',
                                          auto_adjust=False,actions=False,raise_errors=True)
                obj[ticker]={str(t.date()):[float(r.Open),float(r.Close)]
                             for t,r in df.iterrows() if r.Open>0 and r.Close>0}
                print(ticker,len(obj[ticker]))
                break
            except Exception:
                if attempt==2:
                    raise
                time.sleep(2)
    sundays=[date(2021,1,3)+timedelta(days=i*7) for i in range(312)]
    windows=[]
    for d in sundays:
        fri=d-timedelta(days=2)
        mon=d+timedelta(days=1)
        if any(sessions.get(str(day))!='16:00' for day in (fri,mon)):
            continue
        if any(day.month%3==0 and 8<=day.day<=22 for day in (fri,d,mon)):
            continue
        start=int(datetime(fri.year,fri.month,fri.day,17,tzinfo=NY).timestamp())
        end=int(datetime(d.year,d.month,d.day,17,45,tzinfo=NY).timestamp())
        windows.append((str(d),start,end))
    obj['windows']=windows
    stamps=[f'{y}-{m:02}' for y in range(2021,2027) for m in range(1,13) if (y,m)!=(2026,12)]
    stamps += [f'2026-12-{i:02}' for i in range(1,8)]
    coins=('BTCUSDT','ETHUSDT')
    with ThreadPoolExecutor(max_workers=5) as pool:
        bars={k:{} for k in coins}
        for sym,rows in pool.map(spot,[(k,m) for k in coins for m in stamps]):
            bars[sym].update(rows)
        obj['spot']={k:{} for k in coins}
        for k in coins:
            for d,a,b in windows:
                keys=range(a,b,900)
                if all(t in bars[k] for t in keys):
                    obj['spot'][k][d]=[bars[k][a][0],bars[k][b-900][1],sum(bars[k][t][2] for t in keys)]
            print(k,len(obj['spot'][k]),len(windows))
        obj['oi']={k:{} for k in coins}
        for sym,t,value in pool.map(metrics,[(k,t) for k in coins for _,a,b in windows for t in (a,b)]):
            obj['oi'][sym][t]=value
        for k in coins:
            print('OI',k,sum(bool(x) for x in obj['oi'][k].values()))
    out=Path('source.json')
    out.write_text(json.dumps(obj,allow_nan=False))
    print(hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    main()

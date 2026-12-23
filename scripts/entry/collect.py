"""Public historical data, no account connection."""
import csv, io, json, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def fetch(url):
    for i in range(3):
        try:
            request = urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(request,timeout=18) as f:
                return f.read()
        except OSError as exc:
            if i==2 or getattr(exc,'code',0)==404:
                raise
            time.sleep(i+1)


def proxy(month):
    prefix = 'https://data.binance.vision/data/futures/um/monthly/klines/BTCDOMUSDT/15m/'
    z = zipfile.ZipFile(io.BytesIO(fetch(prefix+'BTCDOMUSDT-15m-'+month+'.zip')))
    rows = csv.reader(z.read(z.namelist()[0]).decode().splitlines())
    return {int(r[0])//1000+900:float(r[4]) for r in rows if r and r[0].isdigit()}


def stocks(symbol):
    for host in ['query1','query2']:
        try:
            url = f'https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?period1=1671408000&period2=1796083200&interval=1d'
            obj = json.loads(fetch(url))['chart']['result'][0]
            q = obj['indicators']['quote'][0]
            return {datetime.fromtimestamp(t,ZoneInfo('America/New_York')).date().isoformat():[o,c]
                    for t,o,c in zip(obj['timestamp'],q['open'],q['close']) if o and c}
        except Exception as exc:
            print(host,str(exc)[:100])
    raise ValueError(symbol)


if __name__=='__main__':
    with open('dates.csv') as f:
        times = [int(x[0])-60 for x in csv.reader(f)]
    months = sorted({datetime.fromtimestamp(t-s,timezone.utc).strftime('%Y-%m')
                     for t in times for s in (900,87300)})
    for kind in ['chart_crypto_dominance','chart_crypto_market_cap']:
        try:
            url = 'https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical?format='+kind+'&interval=1d&timeStart=1671408000&timeEnd=1796083200'
            raw = fetch(url)
            print(kind, len(raw), raw[:500])
            json.dump(json.loads(raw),open(kind+'.json','w'))
        except Exception as e:
            print(kind,str(e)[:100])
    with ThreadPoolExecutor(5) as pool:
        bars = {t:p for chunk in pool.map(proxy,months) for t,p in chunk.items()}
    us = [stocks(s) for s in ('SPY','QQQ')]
    with open('external.jsonl','w') as f:
        for t in times:
            day = datetime.fromtimestamp(t,timezone.utc).date().isoformat()
            prev = [max(d for d in series if d<day) for series in us]
            assert prev[0]==prev[1]
            print(json.dumps([t,bars.get(t-86400),bars.get(t),prev[0],*[x[prev[0]] for x in us]]),file=f)

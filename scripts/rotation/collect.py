"""Public historical data, no account connection."""
import csv, io, json, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone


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

from datetime import date, timedelta
import sys

START = date(2021,11,20)
END = date(2026,12,1)
DAYS = [(START+timedelta(days=i)).isoformat() for i in range((END-START).days)]
MONTHS = sorted({d[:7] for d in DAYS})
BASE = 'https://data.binance.vision/data/futures/um/'


def archive(path):
    try:
        z = zipfile.ZipFile(io.BytesIO(fetch(BASE+path+'.zip')))
        return z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()
    except Exception as exc:
        print(path,str(exc)[:65],flush=True)
        return []


def interest(day):
    raw = archive(f'daily/metrics/{coin}/{coin}-metrics-{day}')
    for r in csv.DictReader(raw):
        if r['create_time']==day+' 19:45:00':
            value = float(r['sum_open_interest'] or 'nan')
            if 0<value<float('inf'):
                return value
    return None


def monthly(month):
    out = {}
    kinds = ['klines'] if coin=='BTCDOMUSDT' else ['klines','markPriceKlines','fundingRate']
    for kind in kinds:
        freq = {'klines':'5m','markPriceKlines':'1h','fundingRate':''}[kind]
        if coin=='BTCDOMUSDT':
            freq='1h'
        spec = freq or kind
        path = f'monthly/{kind}/{coin}/'+(freq+'/' if freq else '')+f'{coin}-{spec}-{month}'
        for r in csv.reader(archive(path)):
            if not r or not r[0].isdigit():
                continue
            t = int(r[0])//1000
            d = datetime.fromtimestamp(t,timezone.utc).date().isoformat()
            if d not in out:
                out[d]={}
            row = out[d]
            if kind=='fundingRate':
                row.setdefault('rates',[]).append([t,int(r[1]),float(r[2])])
            elif kind=='markPriceKlines':
                if t%86400==0:
                    row['mark']=float(r[1])
            elif coin=='BTCDOMUSDT':
                if t%86400==0:
                    row['proxy']=float(r[1])
            elif t%86400 in (7500,72000,72300) and float(r[5])>0:
                row[{7500:'exit',72000:'ref',72300:'enter'}[t%86400]]=float(r[1])
    return out


def context():
    result = {}
    for year in range(2021,2027):
        a = max(START,date(year,1,1))
        b = min(END,date(year+1,1,1))
        epoch = lambda d:(d-date(1970,1,1)).days*86400
        url = 'https://api.coinmarketcap.com/data-api/v3/global-metrics/quotes/historical?format=chart_crypto_dominance&interval=1d'
        raw = json.loads(fetch(url+f'&timeStart={epoch(a)}&timeEnd={epoch(b)}'))
        for r in raw['data']['quotes']:
            if r['timestamp'].endswith('T00:00:00.000Z'):
                result.setdefault(r['timestamp'][:10],{})['share']=r['btcDominance']
    raw = json.loads(fetch('https://stablecoins.llama.fi/stablecoincharts/all'))
    print(str(raw[0])[:500])
    for r in raw:
        t = int(r['date'])
        d = datetime.fromtimestamp(t,timezone.utc).date().isoformat()
        if d in DAYS and t%86400==0:
            result.setdefault(d,{})['stable']=sum(r['totalCirculatingUSD'].values())
    return result


if __name__=='__main__':
    coin = sys.argv[1]
    result = {}
    if coin=='context':
        result=context()
    else:
        with ThreadPoolExecutor(4) as pool:
            for chunk in pool.map(monthly,MONTHS):
                result.update(chunk)
            if coin!='BTCDOMUSDT':
                for d,v in zip(DAYS,pool.map(interest,DAYS)):
                    result.setdefault(d,{})['oi']=v
    for key in sorted({k for r in result.values() for k in r}):
        print(key,sum(bool(r.get(key)) for r in result.values()))
    with open(coin+'.json','w') as f:
        json.dump(result,f,sort_keys=True)

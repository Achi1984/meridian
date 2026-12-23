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

START = date(2021,9,1)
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


def month(item):
    coin, m = item
    marks, refs = {}, {}
    def read(unit,kind,freq,period,wanted):
        rows = archive(f'{unit}/{kind}/{coin}/{freq}/{coin}-{freq}-{period}')
        for r in csv.reader(rows):
            if r and r[0].isdigit():
                t = int(r[0])//1000
                if t%3600 or float(r[1])<=0:
                    continue
                if kind=='klines':
                    if t%86400==72000 and float(r[5])>0:
                        refs[t]=float(r[1])
                elif t in wanted:
                    marks.setdefault(t,float(r[1]))
    if m<='2021-11':
        read('monthly','klines','1h',m,set())
    if m>='2021-12':
        days = [d for d in DAYS if d.startswith(m)]
        starts = [int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()) for d in days]
        wanted = {t+h*3600 for t in starts for h in range(24)}
        read('monthly','markPriceKlines','1h',m,wanted)
        for day,t in zip(days,starts):
            if any(t+h*3600 not in marks for h in range(24)):
                read('daily','markPriceKlines','1m',day,wanted)
    return coin,marks,refs


if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool, open('hours.csv','w') as f:
        out = csv.writer(f,lineterminator='\n')
        for coin,marks,refs in pool.map(month,[(c+'USDT',m) for c in ('BTC','ETH','SOL','XRP') for m in MONTHS]):
            for series,kind in [(marks,'mark'),(refs,'ref')]:
                for t,p in sorted(series.items()):
                    out.writerow([coin[:3],kind,t,p])

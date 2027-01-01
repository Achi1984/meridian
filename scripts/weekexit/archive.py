"""Public historical contracts. No current listings filter."""
import csv, io, json, time, urllib.parse, urllib.request, zipfile, re, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

BASE = 'data/futures/um/'
PREFIX = BASE+'monthly/klines/'
S3 = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?'


def fetch(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(url,timeout=35) as f:
                return f.read()
        except Exception as e:
            if i==3 or getattr(e,'code',0)==404:
                raise
            time.sleep(2**i)


def listing(prefix):
    marker = ''
    results = set()
    while True:
        params = dict(prefix=prefix,delimiter='/',marker=marker)
        root = ET.fromstring(fetch(S3+urllib.parse.urlencode(params)))
        tag = '{*}CommonPrefixes/{*}Prefix' if prefix==PREFIX else '{*}Contents/{*}Key'
        results.update(x.text for x in root.findall(tag))
        if root.findtext('{*}IsTruncated')!='true':
            return sorted(results)
        marker = root.findtext('{*}NextMarker') or max(results)


def rows(path):
    z = zipfile.ZipFile(io.BytesIO(fetch('https://data.binance.vision/'+urllib.parse.quote(path))))
    return z.read(z.namelist()[0]).decode('utf-8-sig').splitlines()


def paths(sym):
    return [p for p in listing(PREFIX+sym+'/1d/')
            if p.endswith('.zip') and '2021-10'<=p[-11:-4]<='2026-11']


def daily(path):
    sym = path.split('/')[5]
    try:
        out = []
        for r in csv.reader(rows(path)):
            if not r or not r[0].isdigit():
                continue
            d = datetime.fromtimestamp(int(r[0])/1000,timezone.utc)
            if d.hour==0 and d.minute==0 and float(r[7])>0:
                out.append([sym,d.date().isoformat(),r[1],r[4],r[7]])
        if out:
            return out
    except Exception as exc:
        print(path,str(exc)[:65])
    return [[sym,'missing',path,'','']]


if __name__=='__main__':
    i = int(sys.argv[1])
    symbols = [p[len(PREFIX):-1] for p in listing(PREFIX)
               if p.endswith('USDT/') and '_' not in p]
    assert len(symbols)>150, len(symbols)
    with ThreadPoolExecutor(5) as pool, open(f'days{i}.csv','w') as f:
        keys = [p for group in pool.map(paths,symbols[i::8]) for p in group]
        print(len(symbols),len(keys),flush=True)
        assert keys
        writer = csv.writer(f,lineterminator='\n')
        for result in pool.map(daily,keys):
            writer.writerows(result)

"""Public OKX monthly archives and historical mark candles only."""
import csv,io,zipfile,urllib.request,urllib.parse,urllib.error,hashlib,time,sys,json,gzip
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor

def month(inst,ym,kind):
    folder='swaprates' if kind=='fundingrates' else kind
    slug=urllib.parse.quote(inst)+'-'+kind+'-'+ym+'.zip'
    return 'https://static.okx.com/cdn/okex/traderecords/'+folder+'/monthly/'+ym.replace('-','')+'/'+slug+'?v=1001'

def download(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=22) as f:
                data=f.read(40_000_001)
            if len(data)>40_000_000: raise ValueError('oversize')
            return data
        except urllib.error.HTTPError as e:
            if e.code in (403,404) or attempt==2: raise
        except OSError:
            if attempt==2: raise
        time.sleep(2**attempt)

def rows(payload):
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        info,=z.infolist()
        if info.file_size>150_000_000: raise ValueError('oversize')
        with z.open(info) as f:
            yield from csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig'))

def probe():
    urls=[month('BERA-USDT-SWAP','2025-02',k) for k in ('candlesticks','fundingrates')]
    urls.append('https://www.okx.com/api/v5/market/history-mark-price-candles?instId=BERA-USDT-SWAP&bar=1H&after=1739750400000&limit=2')
    for url in urls:
        try:
            raw=download(url)
            if '.zip?' in url:
                import itertools
                print(url,list(itertools.islice(rows(raw),3)))
            else: print(url,raw[:200])
        except Exception as e: print(url,str(e))

if __name__=='__main__': probe()

"""Public historical snapshots for the predeclared windows only."""
import csv,io,json,time,zipfile,urllib.request,urllib.parse
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq

def fetch(url):
    try:
        with urllib.request.urlopen(url,timeout=12) as res:return res.read()
    except Exception as e:return str(getattr(e,'code',type(e).__name__))

def direct(key):
    c,d=key
    path=f'{c}/{c}-liquidationSnapshot-{d}.zip'
    raw=fetch('https://data.binance.vision/data/futures/um/daily/liquidationSnapshot/'+urllib.parse.quote(path))
    if isinstance(raw,str):return ['vision',c,d,raw]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        a=list(csv.reader(z.read(z.namelist()[0]).decode().splitlines()))
    return ['vision',c,d,[[r[0],r[1]] for r in a]]

def hourly(key):
    c,t=key
    path=f'binance_futures/{t:%Y-%m-%d/%H}/{c}_liquidations.parquet'
    raw=fetch('https://api.cryptohftdata.com/v1/download?file='+urllib.parse.quote(path))
    if isinstance(raw,str):return ['hft',c,str(t),raw]
    try:
        if raw.startswith(b'{'):
            payload=json.loads(raw)
            url=payload.get('url') or payload.get('download_url')
            if not url:return ['hft',c,str(t),'fields:'+','.join(payload.keys())]
            host=urllib.parse.urlparse(url).hostname or ''
            if not url.startswith('https://') or not host.endswith(('.amazonaws.com','.cryptohftdata.com','.cloudflarestorage.com')):
                return ['hft',c,str(t),'host:'+host]
            raw=fetch(url)
            if isinstance(raw,str):return ['hft',c,str(t),raw]
        if raw[:2]==b'\x1f\x8b':
            import gzip
            raw=gzip.decompress(raw)
        if raw[:4]!=b'PAR1':return ['hft',c,str(t),'format:'+raw[:8].hex()+':'+str(len(raw))]
        data=pq.ParquetFile(io.BytesIO(raw)).read()
        rows=[[x['event_time'],x['received_time'],x['side']] for x in data.to_pylist() if x['symbol']==c]
        return ['hft',c,str(t),rows]
    except Exception as e:return ['hft',c,str(t),type(e).__name__+':'+str(e)[:90]]

if __name__=='__main__':
    days=set()
    hours=set()
    for c,d,h in list(csv.reader(open('jobs.csv')))[1:]:
        assert c.isalnum() and c.endswith('USDT')
        for i in range(-3,3):
            t=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)+timedelta(hours=int(h)+i)
            assert str(t.date())<'2026-12-01'
            days.add((c,str(t.date())))
            if str(t.date())>='2025-06-28':hours.add((c,t))
    with open('liq0.jsonl','w') as f,ThreadPoolExecutor(4) as pool:
        for x in pool.map(direct,sorted(days)):print(json.dumps(x),file=f)
        for k in sorted(hours):
            print(json.dumps(hourly(k)),file=f,flush=True)
            time.sleep(1.05)

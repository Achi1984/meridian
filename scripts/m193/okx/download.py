"""Reconstruct #2615 OHLCV and funding from public OKX market archives."""
import csv, io, json, zipfile, time, sys, hashlib, math
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
END, STEP = 1797811200000, 900000
START = END - 365*86400000
ROOT = 'https://www.okx.com/api/v5/'
SYMS = ('ETH','ENA','ALGO')

def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year >= 2027:
        raise ValueError('holdout')

def fetch(task):
    guard()
    file,url = task
    if file.exists():
        return
    for attempt in range(4):
        guard()
        try:
            raw = subprocess.check_output(['curl','-fsSL','--max-time','20',url])
            if file.suffix == '.zip':
                zipfile.ZipFile(io.BytesIO(raw)).close()
            else:
                obj = json.loads(raw)
                if obj['code'] != '0' or not obj['data']:
                    raise ValueError(str(obj)[:100])
                raw = json.dumps(obj['data']).encode()
            guard()
            file.write_bytes(raw)
            return
        except Exception as e:
            if attempt == 3:
                raise RuntimeError(file) from e
            time.sleep(2**attempt)

from itertools import zip_longest
def first(sym):
    return 1759276800000 if sym=='ENA' else 1704067200000

def tasks(folder,sym):
    inst=sym+'-USDT-SWAP'
    for i in range(math.ceil((START-first(sym))/(300*STEP))):
        yield folder/f'{sym}-bar-{i}', ROOT+f'market/history-candles?instId={inst}&bar=15m&after={START-i*300*STEP}&limit=300'
    for y in ([2025] if sym=='ENA' else [2024,2025]):
        for m in range(10 if sym=='ENA' else 1,13):
            month=f'{y}-{m:02}'
            name=f'{inst}-fundingrates-{month}.zip'
            yield folder/name,'https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/'+month.replace('-','')+'/'+name+'?v=1001'

def download(folder):
    guard()
    folder.mkdir(exist_ok=True,parents=True)
    jobs = [job for pair in zip_longest(*(tasks(folder,s) for s in SYMS)) for job in pair if job]
    with ThreadPoolExecutor(12) as pool:
        futures=[pool.submit(fetch,job) for job in jobs]
        for job,f in zip(jobs,futures):
            f.result()

INPUT={
    'ALGO':'4128f5f4d1730e23bffa98c56763257ad1abede4f88f4fc27d7a6ec0a52028af',
    'ETH':'15391dd2e3a3dbc9c884c7198908c0025f1208bde34adff155cc09d5d22af82f',
    'ENA':'6d40d3dff1ba7911166ad4eb1bdfd45236a87f00ca8bc0a8be87b4efeac99f77'
}
OUTPUT={
    'ETH':'09ef8528e16373314a77c00d93ff72e775ce3de9cd62a97bb18d31527ea42155',
    'ENA':'cf86460856c72b08e8aba8adfea70a2154e118c62dfa86ff09389d6e6a703817',
    'ALGO':'efc218aeab571604adf608fb347e13dfdec8b911f27c4de4d3639c8cff7a3ebb'
}

def rebuild(root,old,sym):
    guard()
    raw=(old/f'{sym}.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=INPUT[sym]: raise ValueError('annual invariant')
    baseline=json.loads(raw)
    bars={x['time']:x for x in baseline['bars']}
    rates={int(k):v for k,v in baseline['rates'].items()}
    overlap=adjusted=lag=0
    for p,_ in tasks(root/'okx',sym):
        guard()
        if p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:
                member,=z.namelist()
                for r in csv.DictReader(io.StringIO(z.read(member).decode())):
                    raw_t=int(r['funding_time'])
                    t=(raw_t//3600000)*3600000
                    if t<first(sym):continue
                    if raw_t-t>10000 or t>=END: raise ValueError(raw_t)
                    lag=max(lag,raw_t-t)
                    adjusted+=int(t!=raw_t)
                    v=float(r['funding_rate'])
                    if r['instrument_name']!=sym+'-USDT-SWAP' or not math.isfinite(v) or rates.get(t,v)!=v:
                        raise ValueError((sym,t))
                    if t in rates and t<START: raise ValueError('duplicate')
                    overlap+=int(t in rates)
                    rates[t]=v
        else:
            for x in json.loads(p.read_bytes()):
                t=int(x[0])
                if t<first(sym): continue
                o,h,l,c,v=map(float,x[1:6])
                if t in bars or x[-1]!='1' or not (0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=v<math.inf):
                    raise ValueError((sym,t))
                bars[t]=dict(time=t,open=o,high=h,low=l,close=c,volume=v)
    grid=sorted(bars)
    if grid!=list(range(first(sym),END,STEP)): raise ValueError(('bars',sym,len(grid)))
    change=1791532800000 if sym=='ENA' else first(sym)
    expected=list(range(first(sym),change,16*STEP))+list(range(change,END,32*STEP))
    if sorted(rates)!=expected: raise ValueError(('funding',sym,len(rates)))
    panel=dict(bars=[bars[k] for k in grid],rates={k:rates[k] for k in expected})
    data=json.dumps(panel,allow_nan=False).encode()
    digest=hashlib.sha256(data).hexdigest()
    print(sym,len(bars),len(rates),overlap,adjusted,lag,digest)
    if digest!=OUTPUT[sym]: raise ValueError('archive mismatch')
    guard()
    (root/(sym+'.json')).write_bytes(data)

if __name__=='__main__':
    root,old=map(Path,sys.argv[1:])
    download(root/'okx')
    for s in SYMS: rebuild(root,old,s)

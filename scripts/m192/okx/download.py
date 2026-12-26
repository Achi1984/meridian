"""Reconstruct #2611 OHLCV and funding from public OKX market archives."""
import csv, io, json, zipfile, time, sys, hashlib, math
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
END, STEP = 1797811200000, 900000
START = END - 365*86400000
ROOT = 'https://www.okx.com/api/v5/'
SYMS = ('ETH','ENA')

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

def tasks(folder,sym):
    inst = sym+'-USDT-SWAP'
    yield folder/f'{sym}-rate-0', ROOT+f'public/funding-rate-history?instId={inst}&after={END}&limit=100'
    for month in ['2025-12']+[f'2026-{m:02}' for m in range(1,12)]:
        name = f'{inst}-fundingrates-{month}.zip'
        yield folder/name, 'https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/'+month.replace('-','')+'/'+name+'?v=1001'
    for i in range(117):
        yield folder/f'{sym}-bar-{i}', ROOT+f'market/history-candles?instId={inst}&bar=15m&after={END-i*300*STEP}&limit=300'

def download(folder):
    guard()
    folder.mkdir(exist_ok=True,parents=True)
    jobs = [job for pair in zip(*(tasks(folder,s) for s in SYMS)) for job in pair]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(fetch,jobs))

CHANGE = 1791532800000  # 2026-10-09 08:00 UTC, last 4h settlement on ENA
PIN = {
    'ETH': '15391dd2e3a3dbc9c884c7198908c0025f1208bde34adff155cc09d5d22af82f',
    'ENA': '6d40d3dff1ba7911166ad4eb1bdfd45236a87f00ca8bc0a8be87b4efeac99f77'
}

def funding_grid(sym):
    if sym == 'ENA':
        return list(range(START, CHANGE, 16*STEP)) + list(range(CHANGE, END, 32*STEP))
    if sym == 'ETH':
        return list(range(START, END, 32*STEP))
    raise ValueError(sym)

def rebuild(folder,sym,archive):
    guard()
    rates,bars = {},{}
    overlap=0
    for p,_ in tasks(folder,sym):
        guard()
        if p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:
                member, = z.namelist()
                for r in csv.DictReader(io.StringIO(z.read(member).decode())):
                    t = int(r['funding_time'])
                    if not START <= t < END:
                        continue
                    v = float(r['funding_rate'])
                    if r['instrument_name'] != sym+'-USDT-SWAP' or rates.get(t,v) != v:
                        raise ValueError((sym,t))
                    overlap += int(t in rates)
                    rates[t] = v
        elif '-bar-' in p.name:
            for x in json.loads(p.read_bytes()):
                t=int(x[0])
                if START <= t < END:
                    o,h,l,c,v = map(float,x[1:6])
                    if t in bars or x[-1]!='1' or not (0<l<=min(o,c)<=max(o,c)<=h and v>=0 and math.isfinite(h) and math.isfinite(v)):
                        raise ValueError((sym,t))
                    bars[t]=dict(time=t,open=o,high=h,low=l,close=c,volume=v)
        else:
            for r in json.loads(p.read_bytes()):
                t=int(r['fundingTime'])
                if r['instId']!=sym+'-USDT-SWAP' or t in rates or not START<=t<END:
                    raise ValueError((sym,t))
                rates[t]=float(r['realizedRate'])
    if sorted(rates)!=funding_grid(sym) or not all(map(math.isfinite,rates.values())):
        raise ValueError('funding coverage')
    if sorted(bars)!=list(range(START,END,STEP)):
        raise ValueError('bar coverage')
    guard()
    if hashlib.sha256(archive.read_bytes()).hexdigest()!='5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe':
        raise ValueError('archive hash')
    with zipfile.ZipFile(archive) as z:
        old=json.loads(z.read('alt-results/'+sym+'.json'))
    data=dict(bars=[bars[k] for k in sorted(bars)], rates={k:rates[k] for k in sorted(rates)})
    if old['bars']!=data['bars'][-5760:] or {int(k):v for k,v in old['rates'].items()}!={k:rates[k] for k in sorted(rates)[-180:]}:
        raise ValueError('MQ15 overlap')
    content=json.dumps(data,allow_nan=False).encode()
    digest=hashlib.sha256(content).hexdigest()
    print(sym,len(bars),len(rates),overlap,digest)
    if digest!=PIN[sym]:
        raise ValueError('changed panel')
    guard()
    (folder/(sym+'.json')).write_bytes(content)

if __name__=='__main__':
    folder,archive=map(Path,sys.argv[1:])
    download(folder)
    for sym in SYMS:
        rebuild(folder,sym,archive)

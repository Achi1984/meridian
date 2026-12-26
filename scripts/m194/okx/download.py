"""Reconstruct #2620 OHLCV and funding from public OKX market archives."""
import csv, io, json, zipfile, time, sys, hashlib, math
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
END, STEP = 1797811200000, 900000
ROOT = 'https://www.okx.com/api/v5/'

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

START=1704067200000
FIRST=1609459200000
INST='ALGO-USDT-SWAP'
def tasks(folder):
    for y in range(2024,2020,-1):
        for m in range(12,0,-1):
            if (y==2024 and m!=1) or (y==2021 and m!=9): continue
            month=f'{y}-{m:02}'
            name=f'{INST}-fundingrates-{month}.zip'
            yield folder/name,'https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/'+month.replace('-','')+'/'+name+'?v=1001'
    for i in range(math.ceil((START-FIRST)/(300*STEP))):
        yield folder/f'ALGO-bar-{i}', ROOT+f'market/history-candles?instId={INST}&bar=15m&after={START-i*300*STEP}&limit=300'
def download(folder):
    guard()
    folder.mkdir(exist_ok=True,parents=True)
    jobs=list(tasks(folder))
    with ThreadPoolExecutor(12) as pool:
        fs=[pool.submit(fetch,j) for j in jobs]
        for j,f in zip(jobs,fs):
            f.result()

SLOT=32*STEP
CONTINUOUS=1645833600000
BASE='efc218aeab571604adf608fb347e13dfdec8b911f27c4de4d3639c8cff7a3ebb'
PINS={'ALGO.json':'97329a9443463b27ba20d8db80831c086e0c57a12d3a15301128814710072e3f','ALGO_bars.json':'a16a8cfddf24c3ad697e72efb4d7a372da33ac3a694dea135c3c0aa6c9173a3a'}
def rebuild(root,old):
    guard()
    payload=(old/'ALGO.json').read_bytes()
    if hashlib.sha256(payload).hexdigest()!=BASE: raise ValueError('baseline')
    known=json.loads(payload)
    bars={x['time']:x for x in known['bars']}
    rates={int(k):v for k,v in known['rates'].items()}
    times={}
    overlap=0
    for p,_ in tasks(root/'okx'):
        guard()
        if p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:
                member,=z.namelist()
                for r in csv.DictReader(io.StringIO(z.read(member).decode())):
                    t=int(r['funding_time'])
                    k=round(t/SLOT)*SLOT
                    if t<k or (t-k>30000 and t not in (1671353174000,1671389645000)):
                        raise ValueError((k,t))
                    v=float(r['funding_rate'])
                    if r['instrument_name']!=INST or not math.isfinite(v) or rates.get(k,v)!=v or k in times:raise ValueError((k,v))
                    overlap+=int(k in rates)
                    rates[k]=v
                    times[k]=t
        else:
            for x in json.loads(p.read_bytes()):
                t=int(x[0])
                if t<FIRST:continue
                o,h,l,c,v=map(float,x[1:6])
                if t in bars or x[-1]!='1' or not (0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=v<math.inf):
                    raise ValueError(t)
                bars[t]=dict(time=t,open=o,high=h,low=l,close=c,volume=v)
    if sorted(bars)!=list(range(FIRST,END,STEP)): raise ValueError('candles')
    missing=sorted(set(range(FIRST,END,SLOT))-set(rates))
    if not missing or missing[-1]!=1645776000000:raise ValueError(('last gap',missing[-1:]))
    print('missing',len(missing),'overlap',overlap,'adjusted',sum(t!=k for k,t in times.items()),'zero volume',sum(x['volume']==0 for x in bars.values()))
    guard()
    (root/'ALGO_actual_times.json').write_text(json.dumps({k:times[k] for k in sorted(times) if k<START and k!=times[k]}))
    for file,lo in (('ALGO.json',CONTINUOUS),('ALGO_bars.json',FIRST)):
        panel=dict(bars=[bars[k] for k in sorted(bars) if k>=lo],rates={k:rates[k] for k in sorted(rates) if k>=lo})
        if lo==CONTINUOUS and list(panel['rates'])!=list(range(lo,END,SLOT)):raise ValueError('funding')
        encoded=json.dumps(panel,allow_nan=False).encode()
        digest=hashlib.sha256(encoded).hexdigest()
        print(file,len(panel['bars']),len(panel['rates']),digest)
        if digest!=PINS[file]:raise ValueError('changed panel')
        guard()
        (root/file).write_bytes(encoded)

if __name__=='__main__':
    root,old=map(Path,sys.argv[1:])
    download(root/'okx')
    rebuild(root,old)

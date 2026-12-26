"""Public Binance Vision archive only, UTC 15m, no credentials."""
import concurrent.futures as cf
import csv, io, json, hashlib, subprocess, sys, zipfile, math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
STEP=900000
END=1797811200000
START=END-365*96*STEP
SYMBOLS=['ALGO','ETH','ENA']
DATES=['2025-12']+[f'2026-{m:02}' for m in range(1,12)]+[f'2026-12-{d:02}' for d in range(1,21)]
def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year>=2027: raise ValueError('locked')
def fetch(job):
    guard()
    root,s,market,date=job
    name=f'{s}USDT-15m-{date}.zip'
    path=root/'cache'/(market+'-'+name)
    freq='daily' if len(date)>7 else 'monthly'
    prefix='spot' if market=='spot' else 'futures/um'
    url=f'https://data.binance.vision/data/{prefix}/{freq}/klines/{s}USDT/15m/{name}'
    if not path.exists():
        p=subprocess.run(['curl','-fsSL','--max-time','35','--retry','2',url],capture_output=True,check=True)
        guard()
        if not p.stdout.startswith(b'PK'): raise ValueError(name)
        path.write_bytes(p.stdout)
    return path
def parse(x,market):
    unit=1000 if market=='spot' else 1
    t,rem=divmod(int(x[0]),unit)
    if rem or t%STEP or t>=END or int(x[6])!=(t+STEP)*unit-1:
        raise ValueError(('invalid time',t))
    v=float(x[5])
    if not math.isfinite(v) or v<0: raise ValueError('bad volume')
    return t,v
def rebuild(root,s,market,manifest):
    rows={}
    for d in DATES:
        guard()
        name=f'{s}USDT-15m-{d}.zip'
        p=root/'cache'/(market+'-'+name)
        manifest[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
        with zipfile.ZipFile(p) as z:
            member,=z.namelist()
            if member!=name[:-4]+'.csv': raise ValueError(member)
            for x in csv.reader(io.StringIO(z.read(member).decode())):
                if x[0]=='open_time': continue
                t,v=parse(x,market)
                if t<START: continue
                if t in rows: raise ValueError(('duplicate',s,t))
                rows[t]=v
    if sorted(rows)!=list(range(START,END,STEP)): raise ValueError((s,market,len(rows)))
    dest=root/f'{s}_{market}.json'
    dest.write_text(json.dumps([rows[t] for t in sorted(rows)],separators=(',',':')))
    manifest[dest.name]=hashlib.sha256(dest.read_bytes()).hexdigest()
if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    (root/'cache').mkdir(exist_ok=True,parents=True)
    jobs=[(root,s,m,d) for s in SYMBOLS for m in ('spot','perp') for d in DATES]
    with cf.ThreadPoolExecutor(12) as pool:
        list(pool.map(fetch,jobs))
    manifest={}
    for s in SYMBOLS:
        for m in ('spot','perp'):
            rebuild(root,s,m,manifest)
    dest=Path(__file__).with_name('manifest.json')
    if dest.exists() and json.loads(dest.read_text())!=manifest: raise ValueError('input changed')
    dest.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')

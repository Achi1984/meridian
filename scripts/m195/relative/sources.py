"""Public Binance USD-M observations at fixed anchors. No signals beyond 20 Dec 2026."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import csv, io, json, zipfile, subprocess, sys, hashlib, math
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'m194'))
from algo import guard, STEP, END

PEERS=('ADA','ATOM','AVAX','DOT','SOL')
CONTROLS=('BTC','ETH',*PEERS)
def anchors(t):
    guard(t)
    if t >= END or t % STEP: raise ValueError('signal')
    return t-97*STEP,t-STEP

def month(t):
    guard(t)
    d=datetime.fromtimestamp(t/1000,timezone.utc)
    return d.strftime('%Y-%m-%d' if (d.year,d.month)==(2026,12) else '%Y-%m')

def datafile(code,date):
    freq='daily' if len(date)>7 else 'monthly'
    name=f'{code}USDT-15m-{date}.zip'
    return name,f'https://data.binance.vision/data/futures/um/{freq}/klines/{code}USDT/15m/{name}'

def fetch(job):
    root,code,date,ext=job
    guard()
    name,url=datafile(code,date)
    path=root/'cache'/('perp-'+name+ext)
    if path.exists():return True
    p=subprocess.run(['curl','-fsSL','--max-time','35','--retry','2',url+ext],capture_output=True)
    guard()
    if p.returncode or (not ext and not p.stdout.startswith(b'PK')):
        print('missing',path.name,flush=True)
        return False
    path.write_bytes(p.stdout)
    return True

def read_closes(root,code,needed,checks,turnover=None):
    guard()
    vals={}
    for d in sorted({month(x) for x in needed}):
        guard()
        n,_=datafile(code,d)
        p=root/'cache'/('perp-'+n)
        raw=p.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=Path(str(p)+'.CHECKSUM').read_text().split()[0]:raise ValueError(n)
        checks[p.name]=digest
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            if fn!=n[:-4]+'.csv':raise ValueError(fn)
            for x in csv.reader(io.StringIO(z.read(fn).decode())):
                if x[0]=='open_time':continue
                t=int(x[0])
                if turnover is not None:
                    q=float(x[7])
                    if t in turnover or not 0<=q<math.inf or int(x[6])!=t+STEP-1:raise ValueError((n,t,'turnover'))
                    turnover[t]=q
                if t not in needed:continue
                price=float(x[4])
                if t in vals or int(x[6])!=t+STEP-1 or not 0<price<math.inf or not 0<float(x[5])<math.inf:
                    raise ValueError((n,t))
                vals[t]=price
    if set(vals)!=needed:raise ValueError((code,needed-set(vals)))
    return vals

def get_times(prior):
    guard()
    times=sorted(int(p.stem) for p in (prior/'one').glob('*.json'))
    guard(*times)
    if len(set(times))!=123:raise ValueError('123 signals expected')
    return times

if __name__=='__main__':
    guard()
    root,prior=map(Path,sys.argv[1:])
    (root/'cache').mkdir(exist_ok=True,parents=True)
    dates=sorted({month(t) for a in get_times(prior) for t in anchors(a)})
    jobs=[(root,s,d,ext) for s in CONTROLS for d in dates for ext in ('','.CHECKSUM')]
    print(len(jobs),flush=True)
    with ThreadPoolExecutor(12) as pool:
        if not all(list(pool.map(fetch,jobs))):raise ValueError('missing files')

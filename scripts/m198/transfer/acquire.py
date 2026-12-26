from pathlib import Path
import sys,csv,io,json,zipfile,subprocess,hashlib,datetime as dt
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'m19'))
from replay import START,END,OKX,digest,validate,signals,guard,STEP
ROOT=Path('/tmp/m198peer')
M=60000
CUT=START+96*STEP
def symbol(s):
    return ('1000' if s in ('PEPE','SHIB') else '')+s+'USDT'
def read(p):
    guard()
    with zipfile.ZipFile(p) as z:
        for x in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
            if x[0] in ('open_time','create_time'):continue
            yield x
def panels():
    guard()
    p=Path('/tmp/m19.zip')
    if digest(p)!=OKX:raise ValueError('input')
    out={}
    with zipfile.ZipFile(p) as z:
        for name in z.namelist():
            s=Path(name).stem
            if not s.isupper() or s=='ALGO':continue
            q=Path('/tmp/bvol')/(symbol(s)+'-15m-2026-10.zip')
            if not q.exists():continue
            vol={int(x[0]):float(x[7]) for x in read(q) if START<=int(x[0])<CUT}
            if sorted(vol)!=list(range(START,CUT,STEP)):continue
            b,r=validate(json.loads(z.read(name)),START)
            out[s]=(sum(vol.values()),b,r)
    return dict(sorted(out.items(),key=lambda kv:(-kv[1][0],kv[0]))[:32])
def date(t):
    guard(t)
    return dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date().isoformat()
def pending(s,b):
    v=[x['volume'] for x in b]
    cand={b[i]['time']-STEP:i for i in signals(b,v) if i+32<len(b)}
    out=[]
    for d in periods(cand):
        for x in read(Path('/tmp/bvol')/(symbol(s)+'-15m-'+d+'.zip')):
            t=int(x[0])
            if t in cand and float(x[9])>.5*float(x[5]):out.append(cand[t])
    return sorted(out)
def period(t):
    return date(t) if date(t)>='2026-12' else date(t)[:7]
def periods(cand):return sorted({period(t) for t in cand})
def pressure(s,i):
    t=START+(i-1)*STEP
    return (ROOT/f'{s}USDT-15m-{period(t)}.zip',t)
def spot(s,t):
    d=period(t)
    return f'https://data.binance.vision/data/spot/{"daily" if len(d)>7 else "monthly"}/klines/{s}USDT/15m/{s}USDT-15m-{d}.zip'
def download(job):
    path,url=job
    guard()
    if path.exists():return
    p=subprocess.run(['curl','-fsSL','--max-time','15','--retry','1',url],capture_output=True)
    if p.returncode or not p.stdout.startswith((b'PK',b'{')):print('missing',path,flush=True);return
    path.write_bytes(p.stdout)
def fetch(jobs):
    guard()
    with ThreadPoolExecutor(12) as pool:list(pool.map(download,jobs.items()))
def initial():
    guard()
    ROOT.mkdir(exist_ok=True)
    jobs={}
    for s,(v,b,r) in panels().items():
        cand=pending(s,b)
        print(s,len(cand),flush=True)
        for i in cand:
            path,t=pressure(s,i)
            jobs[path]=spot(s,t)
    print('jobs',len(jobs),flush=True)
    fetch(jobs)

def accepted(s,cand,missing=None):
    grouped={}
    if missing is None:missing=[]
    for i in cand:
        path,t=pressure(s,i)
        if path not in grouped:
            grouped[path]={int(x[0])//1000:(float(x[5]),float(x[9])) for x in read(path)} if path.exists() else {}
        if t not in grouped[path]:missing.append(i);continue
        v,b=grouped[path][t]
        if v>0 and b<=.5*v:yield i
    return missing
def times(s,t):
    n=symbol(s)
    for m in (-5,235):
        day=date(t+m*M)
        path=ROOT/f'{n}-metrics-{day}.zip'
        yield path,f'https://data.binance.vision/data/futures/um/daily/metrics/{n}/{path.name}'
def minute(s,t):
    guard(t+6*M)
    return ROOT/f'{s}-{t}.json',f'https://www.okx.com/api/v5/market/history-candles?instId={s}-USDT-SWAP&bar=1m&after={t+6*M}&limit=6'
def second():
    jobs={}
    for s,(v,b,r) in panels().items():
        cand=pending(s,b)
        found=list(accepted(s,cand))
        print(s,len(found),flush=True)
        for i in found:
            t=b[i]['time']
            jobs.update([minute(s,t)])
            if b[i+15]['close']>b[i+13]['close']:jobs.update(times(s,t))
    print('second',len(jobs),flush=True)
    fetch(jobs)

if __name__=='__main__':
    initial()
    second()

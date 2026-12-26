"""M19.76. Gate API returns a moving 180-day historical window."""
import csv,hashlib,json,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'m19'))
from ledger import guard,save
DAY=86400000
MIN=60000
ASOF=1798243200000  # 26 Dec 2026 UTC
def bounds(t):
    guard(t,t+240*MIN)
    if t%900000:raise ValueError('grid')
    return t//1000-300,t//1000+235*60
def gate_url(t):
    a,b=bounds(t)
    return f'https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=ALGO_USDT&from={a}&to={b}&interval=5m&limit=100'
def acquire(cache,t):
    guard(t)
    p=cache/f'{t}.json'
    if not p.exists():
        r=subprocess.run(['curl','-fsSL','--retry','1','--max-time','15',gate_url(t)],capture_output=True,check=True)
        guard()
        sample(json.loads(r.stdout),t)
        p.write_bytes(r.stdout)
    return sample(json.loads(p.read_bytes()),t)
def sample(rows,t):
    a,b=bounds(t)
    if not isinstance(rows,list):raise ValueError('no data')
    panel={}
    for q in rows:
        k,v=q['time'],q['open_interest']
        guard(k*1000)
        if k in panel or type(v)!=int or v<=0:raise ValueError('bad OI')
        panel[k]=v
    if not all(k in panel for k in range(a,b+1,300)):raise ValueError('gap')
    return panel[a],panel[b]
def inputs():
    guard()
    with (P/'m197'/'signals.csv').open() as f:
        rows=[x for x in csv.DictReader(f) if int(x['signal'])-5*MIN>=ASOF-180*DAY]
    if len(rows)!=13:raise ValueError('signal coverage')
    return rows
if __name__=='__main__' and sys.argv[1]=='fetch':
    guard()
    cache=Path(sys.argv[2])
    cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        print(list(pool.map(lambda x:acquire(cache,int(x['signal'])),inputs())))

def ticker(path,t):
    import gzip,math
    target=[s*1000000 for s in bounds(t)]
    points=[None,None]
    with gzip.open(path,'rt') as f:
        for x in csv.DictReader(f):
            if x['symbol']!='ALGOUSDT' or x['exchange']!='bybit':raise ValueError('instrument')
            if not x['open_interest']:continue
            local=int(x['local_timestamp'])
            stamp=int(x['timestamp'])
            for i,k in enumerate(target):
                if max(stamp,local)<=k and k-min(stamp,local)<=300000000:
                    val=float(x['open_interest'])
                    if not math.isfinite(val) or val<=0:raise ValueError('OI')
                    if not points[i] or local>points[i][0]:points[i]=(local,val)
    if not all(points):raise ValueError('stale OI')
    return points

def export(cache,out):
    guard()
    items=[]
    def record(row,market,a,b,ages,path):
        t=int(row['signal'])
        change=b/a-1
        oi=float(row['oi'])
        items.append(dict(utc=row['utc'],exchange=market,first=a,last=b,age1_ms=ages[0],age2_ms=ages[1],
             change=change,binance=oi,same_gate=int((oi>0)==(change>0)),eligible=int(row['combo']=='480'),
             sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    for row in inputs():
        t=int(row['signal'])
        path=cache/f'{t}.json'
        a,b=sample(json.loads(path.read_bytes()),t)
        record(row,'Gate',a,b,[0,0],path)
    with (P/'m197'/'signals.csv').open() as f:
        for x in csv.DictReader(f):
            day=x['utc'][:10]
            if not day.endswith('-01'):continue
            t=int(x['signal'])
            path=cache/(day+'.gz')
            if not path.exists():continue
            pts=ticker(path,t)
            record(x,'Bybit',pts[0][1],pts[1][1],[(s*1000000-v[0])/1000 for s,v in zip(bounds(t),pts)],path)
    save(out,items)
if __name__=='__main__' and sys.argv[1]=='export':
    export(Path(sys.argv[2]),Path(sys.argv[3]))

if __name__=='__main__' and sys.argv[1]=='bybit':
    import time
    guard()
    cache=Path(sys.argv[2])
    cache.mkdir(parents=True,exist_ok=True)
    for day in ('2022-05-01','2026-04-01','2026-09-01'):
        path=cache/(day+'.gz')
        if not path.exists():
            guard()
            target='https://datasets.tardis.dev/v1/bybit/derivative_ticker/'+day.replace('-','/')+'/ALGOUSDT.csv.gz'
            raw=subprocess.run(['curl','-fsSL','--max-time','60',target],capture_output=True,check=True)
            guard()
            path.write_bytes(raw.stdout)
            time.sleep(20)

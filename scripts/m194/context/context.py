"""M19.31–32, historic market context only, no orders or live data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import csv, io, json, zipfile, subprocess, sys, hashlib, math
from collections import defaultdict
from bisect import bisect_left

FIRST=1609459200000
END=1797811200000
MIN=60000
BASE='https://data.binance.vision/data/futures/um/daily/'
def guard():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027: raise ValueError('holdout locked')
def day(t):
    if not FIRST-86400000<=t<END: raise ValueError('invalid time')
    return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
def url(typ,d):
    return f'{BASE}{typ}/ALGOUSDT/ALGOUSDT-{typ}-{d}.zip'
def fetch(job):
    root,typ,d=job
    guard()
    file=root/f'{typ}-{d}.zip'
    if file.exists():return True
    p=subprocess.run(['curl','-sSL','--retry','1','--max-time','30',url(typ,d)],capture_output=True)
    guard()
    if p.returncode or not p.stdout.startswith(b'PK'):
        print('missing',typ,d,flush=True)
        return False
    file.write_bytes(p.stdout)
    return True
def need(trades):
    return sorted({day(int(r['entry'])-m*MIN) for r in trades for m in (5,65)})
def acquire(root,trades,types=('metrics',)):
    guard()
    root.mkdir(exist_ok=True,parents=True)
    jobs=[(root,typ,d) for d in need(trades) for typ in types]
    with ThreadPoolExecutor(10) as pool:
        result=list(pool.map(fetch,jobs))
    print(sum(result),'archives out of',len(result),flush=True)
def verify(job):
    root,typ,d=job
    guard()
    file=root/f'{typ}-{d}.zip'
    if not file.exists():return False
    checksum=file.with_suffix('.sha256')
    if not checksum.exists():
        p=subprocess.run(['curl','-fsSL','--retry','1','--max-time','30',url(typ,d)+'.CHECKSUM'],capture_output=True)
        guard()
        if p.returncode:return False
        checksum.write_bytes(p.stdout)
    if checksum.read_text().split()[0]!=hashlib.sha256(file.read_bytes()).hexdigest():
        raise ValueError(f'checksum {d}')
    return True
def tardis(d):
    return 'https://datasets.tardis.dev/v1/binance-futures/liquidations/'+d.replace('-','/')+'/ALGOUSDT.csv.gz'
def sample(job):
    root,d=job
    path=root/(d+'.csv.gz')
    guard()
    if path.exists():return True
    p=subprocess.run(['curl','-fsSL','--retry','1','--max-time','30',tardis(d)],capture_output=True)
    guard()
    if p.returncode or not p.stdout.startswith(b'\x1f\x8b'): return False
    path.write_bytes(p.stdout)
    return True
def get_extra(root,trades):
    dates=need(trades)
    days=sorted({day(int(r['entry'])) for r in trades if day(int(r['entry'])).endswith('-01')})
    with ThreadPoolExecutor(10) as pool:
        m=list(pool.map(sample,[(root,d) for d in days]))
        v=list(pool.map(verify,[(root,'metrics',d) for d in dates]))
    print('Tardis',sum(m),len(m),'OI checksums',sum(v),len(v))
import gzip
from statistics import median

def oi_data(root,dates):
    out={}
    for d in dates:
        guard()
        f=root/f'metrics-{d}.zip'
        if not f.exists() or not f.with_suffix('.sha256').exists():continue
        if not verify((root,'metrics',d)):continue
        with zipfile.ZipFile(f) as z:
            name,=z.namelist()
            for row in csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig'))):
                if row['symbol']!='ALGOUSDT': raise ValueError('symbol')
                t=int(datetime.fromisoformat(row['create_time']).replace(tzinfo=timezone.utc).timestamp()*1000)
                if day(t)!=d or t in out: raise ValueError('OI date or duplicate')
                try: value=float(row['sum_open_interest'])
                except (TypeError,ValueError):continue
                if math.isfinite(value) and value>0:out[t]=value
    return out

def oi_group(oi,t):
    a=oi.get(t-65*MIN)
    b=oi.get(t-5*MIN)
    if a is None or b is None:return 'missing'
    return 'up' if b>a else 'down' if b<a else 'flat'

def last_rate(rates,keys,t):
    i=bisect_left(keys,t)-1
    if i<0 or t-keys[i]>480*MIN:return 'missing'
    return 'negative' if rates[keys[i]]<0 else 'other'

def liquidation(rows,t):
    buy=sell=0
    for r in rows:
        if r['symbol']!='ALGOUSDT' or r['exchange']!='binance-futures':raise ValueError('contract')
        ts,recv=int(r['timestamp']),int(r['local_timestamp'])
        if (t-60*MIN)*1000<=ts<t*1000 and recv<t*1000:
            if r['side']=='buy':buy+=1
            elif r['side']=='sell':sell+=1
            else:raise ValueError('side')
    return buy,sell

def liquidation_obs(root,t):
    d=day(t)
    f=root/(d+'.csv.gz')
    if not d.endswith('-01') or day(t-60*MIN)!=d or not f.exists():return None
    with gzip.open(f,'rt') as stream:
        return liquidation(csv.DictReader(stream),t)

def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        for period in ('all',r['date'][:4],'pre2024' if r['date']<'2024' else 'since2024'):
            for o,f in [(r['oi'],'all'),('all',r['funding']),(r['oi'],r['funding']),('all','all')]:
                groups[period,o,f].append(r)
    totals=[]
    for (period,o,f),a in sorted(groups.items()):
        z=[x['net'] for x in a]
        total=sum(z)
        totals.append(dict(period=period,oi=o,funding=f,n=len(a),win=sum(x>0 for x in z),
            net=round(total,4),mean=round(total/len(a),4),median=round(median(z),4),
            mean_bp=round(sum(x['bp'] for x in a)/len(a),4),
            no3=round(total-sum(sorted([x for x in z if x>0],reverse=True)[:3]),4),
            liquidation_sample=sum(x['buy']!='' for x in a)))
    return totals

def save(path,rows):
    guard()
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def analyze(root,trades,okx,out):
    guard()
    rates={int(k):float(x) for k,x in json.loads(okx.read_text())['rates'].items()}
    keys=sorted(rates)
    if not keys or keys[-1]>=END or any(not math.isfinite(x) for x in rates.values()):raise ValueError('rates')
    oi=oi_data(root,need(trades))
    rows=[]
    for trade in trades:
        guard()
        t=int(trade['entry'])
        if not FIRST<=t<END:raise ValueError('calendar')
        o=oi_group(oi,t)
        rate=last_rate(rates,keys,t)
        sample=liquidation_obs(root,t)
        buy,sell=sample if sample is not None else ('','')
        rows.append(dict(date=day(t),entry=t,oi=o,funding=rate,buy=buy,sell=sell,net=float(trade['net']),
            bp=10000*float(trade['net'])/(float(trade['qty'])*float(trade['entry_px']))))
    if len(set(r['entry'] for r in rows))!=len(rows): raise ValueError('duplicates')
    out.mkdir(exist_ok=True,parents=True)
    save(out/'groups.csv',summarize(rows))
    save(root/'matched.csv',rows)
    samples=sorted({x['date'] for x in rows if x['buy']!=''})
    saves=[dict(date=d,source=tardis(d),sha256=hashlib.sha256((root/(d+'.csv.gz')).read_bytes()).hexdigest()) for d in samples]
    if saves: save(out/'samples.csv',saves)
    print('entries',len(rows),'OI dates',len(need(trades)),'sample days',len(samples))

if __name__=='__main__':
    guard()
    root,log,okx,out=map(Path,sys.argv[1:])
    with log.open() as f:
        trades=[r for r in csv.DictReader(f) if r['run']=='full_long_7']
    if not trades:raise ValueError('no trades')
    acquire(root,trades)
    get_extra(root,trades)
    analyze(root,trades,okx,out)

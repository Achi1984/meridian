"""Frozen #2606. Only volume changes, same OKX prices and funding."""
from ledger import guard, settle, save, journal
from statistics import median
from pathlib import Path
from math import isfinite
import sys, csv, io, zipfile, json, hashlib
STEP=900000
START=1792627200000
END=1797811200000
OKX='5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe'

def digest(path):
    guard()
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(d,start):
    guard(start)
    b=d['bars']
    r={int(k):v for k,v in d['rates'].items()}
    times=[x['time'] for x in b]
    guard(*times,*r)
    if times!=list(range(start,END,STEP)) or not any(sorted(r)==times[::stride] for stride in (16,32)):
        raise ValueError('coverage')
    for x in b:
        if not (0<x['low']<=min(x['open'],x['close'])<=max(x['open'],x['close'])<=x['high'] and isfinite(x['high']) and 0<=x['volume'] and isfinite(x['volume'])):
            raise ValueError('bad bar')
    if not all(map(isfinite,r.values())): raise ValueError('funding')
    return b,r

def volumes(folder,s,manifest):
    guard()
    symbol=('1000' if s in ('PEPE','SHIB') else '')+s
    data={}
    for path in sorted(folder.glob(symbol+'USDT-15m-*.zip')):
        manifest.append(dict(file=path.name,sha256=digest(path)))
        with zipfile.ZipFile(path) as z:
            name,=z.namelist()
            if name!=path.stem+'.csv': raise ValueError('symbol')
            for x in csv.reader(io.StringIO(z.read(name).decode())):
                if x[0]=='open_time': continue
                t=int(x[0])
                guard(t)
                if t<START: continue
                v=float(x[5])
                if t in data or not isfinite(v) or v<0 or int(x[6])!=t+STEP-1: raise ValueError('bar')
                data[t]=v
    if sorted(data)!=list(range(START,END,STEP)): return None
    return [data[t] for t in sorted(data)]

def signals(b,v):
    if len(b)!=len(v): raise ValueError('alignment')
    for i in range(100,len(b)):
        p=b[i-1]
        if (p['high']>=1.02*b[i-4]['open'] and p['close']<p['open'] and
            p['close']<=.995*p['high'] and v[i-1]>=1.5*median(v[i-97:i-1])):
            yield i

def simulate(s,b,r,v,source,bps,rows,venue='OKX'):
    guard()
    start=b[0]['time']
    run=f'M19-{venue}-{s}-{start}-{source}-{bps}'
    cash=peak=1000.
    dd=0.
    netlist=[]
    free=pending=0
    sig=list(signals(b,v))
    for i in sig:
        if i<free or cash<=0: continue
        j=i+16
        if j>=len(b):
            pending=1
            break
        free=j
        a,e=b[i]['time'],b[j]['time']
        px,ex=b[i]['open'],b[j]['open']
        qty=min(1000.,cash)/px
        events=[(q['time'],q['open'],r[q['time']]) for q in b[i:j+1] if q['time'] in r]
        gross,fees,funding,net=settle(1,qty,a,e,px,ex,events,bps)
        for bar in b[i:j+1]:
            equity=cash+qty*(bar['open']-px)-qty*px*bps/10000-sum(qty*p*f for t,p,f in events if a<t<=bar['time'])
            if bar['time']==e: equity=cash+net
            peak=max(peak,equity)
            dd=max(dd,1-equity/peak)
        netlist.append(net)
        cash+=net
        rows.append(dict(run=run,trade_id=a,model='MQ11',venue=venue,symbol=s,volume_source=source,
                         side=1,entry_ms=a,exit_ms=e,entry_px=px,exit_px=ex,qty=qty,bps=bps,
                         gross=gross,fees=fees,funding_received=funding,net=net,equity=cash))
    total=sum(netlist)
    return dict(venue=venue,symbol=s,days=len(b)//96,volume=source,bps=bps,signals=len(sig),trades=len(netlist),pending=pending,
                net=round(total,6),dd_pct=round(100*dd,6),no3=round(total-sum(sorted([x for x in netlist if x>0],reverse=True)[:3]),6))

def run(archive,folder,extra,out):
    guard()
    out.mkdir(exist_ok=True,parents=True)
    if digest(archive)!=OKX: raise ValueError('archive')
    rows,summary,manifest,coverage=[],[],[],[]
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if name.endswith('/results.json'): continue
            guard()
            s=Path(name).stem if name!='archive/output/history.json' else 'BTC'
            b,r=validate(json.loads(z.read(name)),START)
            if s=='ALGO': base=b,r
            v=volumes(folder,s,manifest)
            coverage.append(dict(symbol=s,okx=len(b),binance='full' if v else 'missing_or_incomplete'))
            for source,values in [('OKX',[x['volume'] for x in b]),('Binance',v)]:
                if values:
                    for cost in (7,14): summary.append(simulate(s,b,r,values,source,cost,rows))
    guard()
    if digest(extra)!="4128f5f4d1730e23bffa98c56763257ad1abede4f88f4fc27d7a6ec0a52028af": raise ValueError("annual archive")
    d=json.loads(extra.read_text())
    b,r=validate(d,d['bars'][0]['time'])
    if len(b)<=5760 or b[-5760:]!=base[0] or any(r[t]!=v for t,v in base[1].items()): raise ValueError('overlap')
    for cost in (7,14): summary.append(simulate('ALGO',b,r,[x['volume'] for x in b],'OKX',cost,rows))
    manifest.append(dict(file=extra.name,sha256=digest(extra)))
    save(out/'results.csv',summary)
    save(out/'coverage.csv',coverage)
    save(out/'inputs.csv',manifest)
    journal(out/'journal.csv',rows)
if __name__=='__main__': run(*map(Path,sys.argv[1:]))

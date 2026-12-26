"""M19.85. Read historical files only. No imports by the paper engine."""
import csv, gzip, hashlib, io, math, sys, zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

P = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'m19'))
from ledger import guard, save

STEP=900000


def rows(p):
    guard()
    with p.open() as f:
        return list(csv.DictReader(f))


def counts(events,t,end):
    guard(t,end)
    buy=sell=0
    for x in events:
        if (x['exchange'],x['symbol'])!=('binance-futures','ALGOUSDT'):
            raise ValueError('contract')
        ts,recv=int(x['timestamp']),int(x['local_timestamp'])
        guard(ts//1000,recv//1000)
        if t*1000<=ts<end*1000 and recv<end*1000:
            if x['side']=='buy':buy+=1
            elif x['side']=='sell':sell+=1
            else:raise ValueError('side')
    return buy,sell


def verified(p,digest):
    guard()
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(p)
    return data


def bars(root,needed):
    jobs=defaultdict(set)
    for t in needed:
        guard(t,t+STEP)
        date=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
        jobs[date if date>='2026-12-01' else date[:7]].add(t)
    result={}
    for d,want in jobs.items():
        guard()
        p=root/f'perp-ALGOUSDT-15m-{d}.zip'
        raw=verified(p,Path(str(p)+'.CHECKSUM').read_text().split()[0])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            fn,=z.namelist()
            if fn!=f'ALGOUSDT-15m-{d}.csv':raise ValueError(fn)
            for x in csv.reader(io.StringIO(z.read(fn).decode())):
                if x[0]=='open_time':continue
                t=int(x[0])
                if t not in want:continue
                if t in result or int(x[6])!=t+STEP-1:raise ValueError(t)
                result[t]=tuple(float(x[k]) for k in (1,4,5,7,9))
    if result.keys()!=needed:raise ValueError('coverage')
    return result


def describe(window,oi):
    if len(window)!=16 or not math.isfinite(oi):raise ValueError('grid')
    for o,c,v,q,b in window:
        if not (all(math.isfinite(x) for x in (o,c,v,q,b)) and o>0 and c>0
                and 0<=b<=v and q>=0 and (v==0)==(q==0)):raise ValueError('bar')
    _,_,volume,quote,buy=map(math.fsum,zip(*window))
    if not volume:raise ValueError('no volume')
    vwap=quote/volume
    first,last=window[0][0],window[-1][1]
    pressure=last>first and last>vwap and buy>volume/2
    group='other'
    if pressure and oi>0:group='expansion'
    if pressure and oi<0:group='contraction'
    return dict(perp_return=last/first-1,vwap=vwap,close_to_vwap=last/vwap-1,
                taker_buy=buy/volume,oi_change=oi,group=group)


def run(root,ctx,out):
    guard()
    raw=rows(P/'m198/signals.csv')
    ext={x['signal']:float(x['difference']) for x in rows(P/'m198/extensions.csv')}
    archive={x['date']:x['sha256'] for x in rows(P/'m194/context/samples.csv')}
    times=[int(x['signal']) for x in raw]
    if len(set(times))!=123 or len(raw)!=123 or len(ext)!=26:raise ValueError('universe')
    panel=bars(root,{t+i*STEP for t in times for i in range(16)})
    records=[]
    for t,x in zip(times,raw):
        end=t+16*STEP
        guard(t,end)
        date=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
        buy=sell=''
        if date in archive and datetime.fromtimestamp((end-1)/1000,timezone.utc).date().isoformat()==date:
            buf=verified(ctx/(date+'.csv.gz'),archive[date])
            buy,sell=counts(csv.DictReader(io.StringIO(gzip.decompress(buf).decode())),t,end)
        data=describe([panel[t+i*STEP] for i in range(16)],float(x['oi4']))
        records.append(dict(utc=x['utc'],**data,liquidation_buy=buy,liquidation_sell=sell,
                            extension_delta=ext.get(str(t),'')))
    summary=[]
    for group in ('expansion','contraction','other'):
        selected=[x for x in records if x['group']==group]
        changes=[x['extension_delta'] for x in selected if x['extension_delta']!='']
        recent=[x['extension_delta'] for x in selected if x['extension_delta']!='' and x['utc'].startswith('2026')]
        top=sum(sorted([a for a in changes if a>0],reverse=True)[:3])
        summary.append(dict(group=group,n=len(selected),covered=sum(x['liquidation_buy']!='' for x in selected),
                            extended=len(changes),positive=sum(x>0 for x in changes),net_delta=sum(changes) if changes else '',
                            median_delta=median(changes) if changes else '',
                            no3=sum(changes)-top if changes else '',extended2026=len(recent),delta2026=sum(recent) if recent else ''))
    out.mkdir(exist_ok=True,parents=True)
    save(out/'evidence.csv',records)
    save(out/'summary.csv',summary)


if __name__=='__main__':run(*map(Path,sys.argv[1:]))

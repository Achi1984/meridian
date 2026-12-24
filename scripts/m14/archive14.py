"""Public OKX module 4. Replay strictly previous L2 quotes, no account APIs."""
import csv, gzip, hashlib, json, math, sys, tempfile, time, urllib.request
from datetime import date
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'m13'/'ok75' if (HERE.parent/'m13'/'ok75').exists() else HERE.parent/'ok75'))
import asks75
DAY,EPOCH,CUTOFF=asks75.DAY,asks75.EPOCH,asks75.CUTOFF
OFFSETS=(0,250,1000,5000)
SHARDS=8

def url(c,day):
    if not '2021-12-01'<=day<='2026-11-30': raise ValueError('scope')
    u=asks75.url(c,day)
    if c in ('DOSUSDT','GRVTUSDT','BTWUSDT'):
        u=u.replace('/orderbook/L2/','/orderbook/pro/L2/')
    return u

def missing(msg):
    return dict(ts_ms=None,bid=None,asks=[],error=msg)

def replay(stream,targets):
    out={}
    asks,bids={},{}
    seen=False
    last=None
    j=0
    def capture(t):
        if not seen or not asks or not bids or last is None: return missing('no_book')
        if not 0<t-last<=300000: return missing('stale')
        b=max(bids)
        if b>=min(asks): return missing('crossed')
        return dict(ts_ms=last,bid=b,bids=[[p,bids[p]] for p in sorted(bids,reverse=True)[:20]],asks=[[p,asks[p]] for p in sorted(asks)[:20]],error='')
    for action,e in stream:
        ts=int(e['ts'])
        if ts>=CUTOFF: raise ValueError('holdout')
        if last is not None and ts<last: raise ValueError('time reversal')
        while j<len(targets) and targets[j]<=ts:
            out[targets[j]]=capture(targets[j])
            j+=1
        if j==len(targets): break
        if action=='snapshot':
            bids.clear()
            asks.clear()
            seen=True
        elif action!='update': raise ValueError('bad action')
        if seen:
            for name,book in [('asks',asks),('bids',bids)]:
                for level in e.get(name,[]):
                    price,qty=float(level[0]),float(level[1])
                    if not (0<price<math.inf and 0<=qty<math.inf): raise ValueError('invalid level')
                    if qty: book[price]=qty
                    else: book.pop(price,None)
        last=ts
    for t in targets[j:]: out[t]=capture(t)
    return out

def collect(job):
    (c,day),batch=job
    digest=''
    try:
        with tempfile.TemporaryFile() as f:
            h=hashlib.sha256()
            with urllib.request.urlopen(url(c,day),timeout=45) as resp:
                while True:
                    block=resp.read(1024*1024)
                    if not block: break
                    if f.tell()+len(block)>850_000_000: raise ValueError('archive too large')
                    h.update(block)
                    f.write(block)
            digest=h.hexdigest()
            f.seek(0)
            out=replay(asks75.events(f),sorted({r[0] for r in batch}))
    except Exception as e:
        msg=repr(e)[:140]
        print(c,day,msg,flush=True)
        out={t:missing(msg) for t,*_ in batch}
    return [dict(coin=coin,day=d,minute=n,offset_ms=ms,sha256=digest,**out[t])
            for t,coin,d,n,ms in batch]


def band(c,d,prev,t):
    from zipfile import ZipFile
    from io import BytesIO,TextIOWrapper
    from datetime import datetime,timezone
    import urllib.parse,urllib.request
    base='https://data.binance.vision/data/futures/um/daily/bookDepth/'
    name=urllib.parse.quote(c)
    with urllib.request.urlopen(base+name+'/'+name+'-bookDepth-'+prev+'.zip',timeout=30) as resp:
        data=resp.read(30000000)
    pairs=defaultdict(dict)
    with ZipFile(BytesIO(data)) as z:
        with z.open(z.namelist()[0]) as f:
            for r in csv.DictReader(TextIOWrapper(f,encoding='utf-8-sig')):
                pct=float(r['percentage'])
                if abs(pct)==1: pairs[r['timestamp']][pct]=float(r['notional'])
    last=max(k for k,a in pairs.items() if len(a)==2)
    ts=int(datetime.fromisoformat(last).replace(tzinfo=timezone.utc).timestamp()*1000)
    if not 0<t-ts<=300000: raise ValueError('stale')
    return dict(ts_ms=ts,bid1=pairs[last][-1],ask1=pairs[last][1],sha256=hashlib.sha256(data).hexdigest(),error='')

def get(job):
    v,c,d=job
    if not ('2021-12-01'<=d<='2026-11-25' and c.isalnum() and c.endswith('USDT')): raise ValueError(job)
    day=date.fromisoformat(d)
    prev=date.fromordinal(day.toordinal()-1).isoformat()
    t=(day-EPOCH).days*DAY
    try:
        if v=='OKX': row=collect(((c,prev),[(t,c,d,0,0)]))[0]
        else: row=band(c,d,prev,t)
    except Exception as exc: row=dict(error=str(exc)[:100])
    return dict(**row,venue=v) | dict(coin=c,day=d)

if __name__=='__main__':
    data=[]
    for i in [0,80]:
        with (HERE.parent/f'm13/ok100/panel{i}.csv').open() as f:
            data.extend((r['venue'],r['coin'],r['day']) for r in csv.DictReader(f))
    shard=int(sys.argv[1])
    with ThreadPoolExecutor(3) as pool,open(f'archive{shard}.jsonl','w') as f:
        for record in pool.map(get,sorted(data)[shard::SHARDS]):
            print(json.dumps(record,allow_nan=False),file=f)

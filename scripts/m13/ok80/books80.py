"""Public OKX module 4. Replay strictly previous L2 quotes, no account APIs."""
import csv, gzip, hashlib, json, math, sys, tempfile, time, urllib.request
from datetime import date
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ok75'))
import asks75
DAY,EPOCH,CUTOFF=asks75.DAY,asks75.EPOCH,asks75.CUTOFF
OFFSETS=(0,250,1000,5000)
SHARDS=16

def jobs(src):
    groups=defaultdict(set)
    for _,batch in asks75.jobs(src):
        for start,c,d,n in batch:
            for ms in OFFSETS:
                t=start+ms
                if t>=CUTOFF: raise ValueError('holdout')
                archive=date.fromordinal(EPOCH.toordinal()+(t-1)//DAY).isoformat()
                groups[c,archive].add((t,c,d,n,ms))
    return [(k,sorted(v)) for k,v in sorted(groups.items())]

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
        return dict(ts_ms=last,bid=b,asks=[[p,asks[p]] for p in sorted(asks)[:20]],error='')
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

if __name__=='__main__':
    i=int(sys.argv[1])
    if not 0<=i<SHARDS: raise ValueError('shard')
    with (HERE.parent/'ok75/jobs.csv').open() as src: data=jobs(src)
    with ThreadPoolExecutor(2) as pool,gzip.open(HERE/f'l2{i}.gz','wt') as f:
        for group in pool.map(collect,data[i::SHARDS]):
            for row in group: print(json.dumps(row,separators=(',',':'),allow_nan=False),file=f)

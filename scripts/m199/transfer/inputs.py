"""M19.86. Unchanged M19.46 series and M19.73 data endpoints."""
from pathlib import Path
import sys,csv,shutil,json
import numpy as np
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'m198'/'transfer'))
import acquire as src
from replay import guard, validate, digest, signals, STEP
CACHE=Path('/tmp/m199transfer')
PREV=Path('/tmp/m198peer')
src.ROOT=CACHE
SYMBOLS=('SOL','XRP','ADA','DOGE','ETH')
FIRST=1704067200000

def panel(s):
    guard()
    root=Path('/tmp/m193' if s=='ETH' else '/tmp/m195transfer')
    with (P/'m195'/'transfer'/'panels.csv').open() as f:
        pin=next(x for x in csv.DictReader(f) if x['market']==s)
    f=root/f'{s}.json'
    if digest(f)!=pin['okx']:raise ValueError('OKX mismatch')
    b,r=validate(json.loads(f.read_bytes()),FIRST)
    passes=[]
    for kind in ('spot','perp'):
        g=root/f'{s}_{kind}.npz'
        if digest(g)!=pin[kind]:raise ValueError('Binance mismatch')
        with np.load(g) as z:
            if not np.array_equal(z['time'],[x['time'] for x in b]):raise ValueError('grid')
            v,q=z['volume'],z['buy']
            passes.append((v>0)&((q<=.5*v) if kind=='spot' else (q>.5*v)))
    idx=[i for i in signals(b,[x['volume'] for x in b]) if all(mask[i-1] for mask in passes) and i+32<len(b)]
    return b,r,idx

def required(s,b,idx):
    for i in idx:
        guard()
        t=b[i]['time']
        yield src.minute(s,t)
        yield from src.times(s,t)

def acquire():
    guard()
    CACHE.mkdir(exist_ok=True)
    jobs={}
    for s in SYMBOLS:
        b,_,idx=panel(s)
        print(s,len(idx),flush=True)
        jobs.update(required(s,b,idx))
    for p in jobs:
        guard()
        if not p.exists() and (PREV/p.name).exists():shutil.copyfile(PREV/p.name,p)
    print('jobs',len(jobs),flush=True)
    src.fetch(jobs)
    print('missing',sum(not p.exists() for p in jobs))
if __name__=='__main__':acquire()

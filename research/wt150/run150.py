"""Fixed WT120 candidates, WT150 transaction and occupancy audit."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'wt120'),str(ROOT/'wt90')]
from study120 import emit
from execution import trade
from history import START,index,f,_month
from archive import MONTHS,COUNT,END
from prints import get


def first_fill(d,limit,prints,delay=1000):
    live=False
    for t,p,buyer_maker in prints:
        if t<delay or t>=900000:
            continue
        if not live:
            if d*(p-limit)<=0:
                return None
            live=True
        if d*(p-limit)<0 and buyer_maker==(d==1):
            return t
    return None


def evidence(d,limit,tape):
    # First observation, first touch and first trade-through by aggressor side.
    seen=set()
    out=[]
    for t,p,b in tape:
        if not 1000<=t<900000:
            continue
        kind=(b,(p>limit)-(p<limit))
        if kind not in seen:
            out.append((t,p,b))
            seen.add(kind)
    return out


def delayed(bars,rates,gaps,j,d,tape):
    if not tape:
        return (j,'missing',None,None),None
    p=bars[j-1][3]
    hit=first_fill(d,p,tape)
    if hit is None:
        return (j,'miss',None,None),None
    n=next(n for n,(t,q,b) in enumerate(tape) if t==hit and d*(q-p)<0 and b==(d==1))
    prices=[x[1] for x in tape[n:]]
    initial=next(q for t,q,b in tape if t>=1000)
    original=bars[j]
    # The delayed path sees only prints from the qualifying trade onwards.
    try:
        bars[j]=(initial,max(prices+[initial]),min(prices+[initial]),*original[3:])
        return trade(bars,rates,gaps,j,len(bars),d,True),hit
    finally:
        bars[j]=original


def load_prices():
    coins=['ALGO','SOL','BTC']
    data={s:[] for s in coins}
    rates={s:{} for s in coins}
    grid={s:{} for s in coins}
    files={}
    tasks=[(s,a,b) for a,b in zip(MONTHS,MONTHS[1:]) for s in coins]
    with ThreadPoolExecutor(6) as pool:
        for s,b,g,r,src in pool.map(_month,tasks):
            data[s].extend(b)
            rates[s].update(r)
            grid[s].update(g)
            files.update(src)
    assert all(len(series)==COUNT for series in data.values())
    gaps={s:{index(t) for t in f.gaps(grid[s],START,END)} for s in ['ALGO','SOL']}
    Path('price_sources.json').write_text(json.dumps(files,sort_keys=True))
    return data,rates,gaps


def main():
    raw=(ROOT/'wt120/inputs.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='3efd17901e84e4d8d80193d2ff478cd48de9794a78d88aceb41a01d1f3f4911c'
    rows=[r for r in json.loads(raw) if r[9] and r[10]]
    algo={r[1] for r in rows if r[0]=='ALGO'}
    assert len(algo)==90 and len(rows)==791
    with ThreadPoolExecutor(2) as pool:
        job=pool.submit(get,algo)
        data,rates,gaps=load_prices()
        tape=job.result()
    log=[]
    for s,j,side,*tail in sorted(rows,key=lambda a:a[1]):
        p,o,h,l,expected=tail[-5:]
        bars=data[s]
        assert (p,o,h,l)==(bars[j-1][3],*bars[j][:3])
        btc=data['BTC'][j-1][3]/data['BTC'][j-97][3]-1
        d=side if s=='SOL' else -side
        args=bars,rates[s],gaps[s],j
        active=trade(*args,COUNT,d)
        item=dict(s=s,j=j,d=d,btc=btc,active=active)
        if s=='ALGO':
            base=trade(*args,COUNT,d,True)
            trades=tape.get(j,[])
            if trades:
                prices=[t[1] for t in trades]
                if (prices[0],max(prices),min(prices),prices[-1])!=(o,h,l,bars[j][3]):
                    print('MISMATCH150',j,flush=True)
                    trades=[]
            test,hit=delayed(*args,d,trades)
            item.update(limit=p,base=base,tape=test,hit=hit,prints=len(trades),
                        zero=first_fill(d,p,trades,0),evidence=evidence(d,p,trades))
        log.append(item)
    print('AUDIT150',len(log),len(tape),sum(r.get('prints',0) for r in log),flush=True)
    emit('ledger.json',json.dumps(log,separators=(',',':'),allow_nan=False))


if __name__=='__main__':
    main()

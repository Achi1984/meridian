"""M19.167. Frozen early ALGO sample, 2022–23 only. No M19.78 paths in 2021."""
import csv
from datetime import datetime,timezone
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import zipfile
import numpy as np

from exits140 import fill,plan
from history import guard,M,value
from phase130 import phase
from profile160 import shape
from protect140 import protections,CHECKS
from weeks import prepare

FIRST=1609459200000
STOP=1704067200000
Q=15*M
DAY=1440*M


def month(t):
    guard(t)
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m')


def benchmark(root,symbol,times):
    needed=set()
    for t in times:
        guard(t+120*M)
        d=t//DAY*DAY
        needed.update(range(d-28*DAY,d,DAY))
        needed.update((t-Q,t+120*M-Q))
    result={}
    for m in sorted(set(map(month,needed))):
        fn=f'perp-{symbol}USDT-15m-{m}.zip'
        p=root/'m195relative/cache'/fn
        if not p.exists():
            p=root/'m19170'/fn
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=Path(str(p)+'.CHECKSUM').read_text().split()[0]:
            raise ValueError('checksum')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            name,=z.namelist()
            with z.open(name) as source:
                for row in csv.DictReader(io.TextIOWrapper(source,encoding='utf-8-sig')):
                    ts=int(row['open_time'])
                    guard(ts+Q)
                    a,b=float(row['open']),float(row['close'])
                    if (ts in result or ts%Q or int(row['close_time'])!=ts+Q-1
                        or not (0<a<math.inf and 0<b<math.inf)):
                        raise ValueError('benchmark grid')
                    result[ts]=(a,b)
    return result


def reference(t,markets):
    d=t//DAY*DAY
    guard(t+120*M)
    data=[]
    for panel in markets:
        daily=[]
        for a in range(d-28*DAY,d,DAY):
            if any(k not in panel for k in range(a,a+DAY,Q)):
                raise ValueError('missing benchmark')
            daily.append(math.log(panel[a+DAY-Q][1]/panel[a][0]))
        data.append(daily)
    return phase(*data)[0], all(p[t+120*M-Q][1]>p[t-Q][1] for p in markets)


def checkpoint(at,bars,series):
    guard(at)
    i=(at-FIRST)//M
    if at%Q or i<240 or at>STOP:
        raise ValueError('checkpoint')
    j=i//15
    window=bars[j-16:j]
    if [r['time'] for r in window]!=list(range(at-16*Q,at,Q)):
        raise ValueError('shape grid')
    def share(k):
        v,b=series['volume'][k-30:k],series['buy'][k-30:k]
        if (len(v)!=30 or len(b)!=30 or not math.fsum(v)>0 or
            any(not 0<=x<=y<math.inf for x,y in zip(b,v))):
            raise ValueError('pressure')
        return math.fsum(b)/math.fsum(v)
    old,new=share(i-30),share(i)
    a,b=series['close'][i-31],series['close'][i-1]
    if not (0<a<math.inf and 0<b<math.inf):
        raise ValueError('invalid close')
    return dict(p=shape(window)=='P',fade=new<old,strong=bool(b>a and new>.5),
                prior_share=old,recent_share=new)


def panel(root=Path('/tmp')):
    guard(STOP)
    root=Path(root)
    folder,pricefile,paths=root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths'
    items=prepare(folder,pricefile,paths)['Adaptive']
    grid={r[0] for r in items}
    longs=[(t+5*M,end,units[7]/x,units[14]/x,x,True)
           for t,x,_,end,units in items if FIRST<=t<STOP]
    times=[x[0]-5*M for x in longs]
    if len(times)!=38 or min(times)<1640995200000:
        raise ValueError('unexpected early cohort')
    markets=[benchmark(root,s,times) for s in ('BTC','ETH')]
    weak=protections(root,longs)
    raw=json.loads(pricefile.read_bytes())
    rates={int(k):v for k,v in raw['rates'].items()}
    guard(max(rates))
    with np.load(root/'m194/ALGO_perp_1m.npz',allow_pickle=False) as z:
        minute=z['time']
        guard(int(minute.max())+M)
        n=(STOP-FIRST)//M
        if not np.array_equal(minute[:n],np.arange(FIRST,STOP,M)):
            raise ValueError('pressure times')
        series={key:z[key][:n] for key in ('close','volume','buy')}
    features,prices={},{}
    for t,(entry,end,_,_,x,_) in zip(times,longs):
        guard(t+720*M)
        label,confirmed=reference(t,markets)
        b=json.loads((paths/f'{t}.json').read_bytes())
        k=plan('protect',t,b,{},weak)
        half=plan('half',t,b,{(t,120):confirmed},weak)
        detail=dict(coin='ALGO',entry=entry,phase=label,first=k,half=half is not None,
                    missing=sum(weak[t,h] is None for h in CHECKS),p=False,fade=False,
                    strong=False,prior_share=None,recent_share=None)
        if k is not None:
            detail.update(checkpoint(t+k*M,raw['bars'],series))
        features['ALGO',entry]=detail
        for hold,f in ((k,1.),(half,.5)):
            if hold is None:
                continue
            j=fill(t,hold,b,grid)
            if not entry<t+j*M<end:
                raise ValueError('early execution')
            for bp in (7,14):
                prices['ALGO',entry,bp,f]=(t+j*M,value(t,b,rates,5,j,x,bp)/x)
    return longs,features,prices


def coverage_2021(root=Path('/tmp')):
    """Raw live-style trigger count only, not a reconstruction of funded trades."""
    from statistics import median
    root=Path(root)
    end=FIRST+365*DAY
    guard(end)
    source=root/'m194'
    data=json.loads((source/'ALGO_bars.json').read_bytes())
    grid=np.arange(FIRST,end,Q)
    n=len(grid)
    b=data['bars'][:n]
    if not np.array_equal([a['time'] for a in b],grid):
        raise ValueError('2021 OKX grid')
    shares=[]
    for venue in ('spot','perp'):
        with np.load(source/f'ALGO_{venue}.npz',allow_pickle=False) as z:
            if not np.array_equal(z['time'][:n],grid):
                raise ValueError('2021 Binance grid')
            vol,buy=z['volume'][:n],z['buy'][:n]
            shares.append(np.divide(buy,vol,out=np.full(n,np.nan),where=vol>0))
    signals=[]
    for j in range(96,n-1):
        p=b[j]
        if (p['high']>=1.02*b[j-3]['open'] and p['close']<p['open'] and p['close']<=.995*p['high']
            and p['volume']>=1.5*median(q['volume'] for q in b[j-96:j])
            and shares[0][j]<=.5<shares[1][j]):
            signals.append(b[j+1]['time'])
    return dict(raw=len(signals),
                paths=sum((root/'m195/paths'/f'{t}.json').exists() for t in signals),
                rates=sum(FIRST<=int(t)<end for t in data['rates']))

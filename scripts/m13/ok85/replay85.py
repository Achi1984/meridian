"""Historical research only. Frozen schedules from #2392. No live interfaces."""
from decimal import Decimal
from pathlib import Path
import math
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ok80'))
from sim80 import inputs, signals_ok, run50, weekly, holm, test_matrix

def positive(x):
    v=Decimal(str(x))
    if not v.is_finite() or v<=0:
        raise ValueError('invalid magnitude')
    return v

def size(target,step,price):
    unit=positive(price)*positive(step)
    n=int(positive(target)//unit)
    return n if n*unit>=5 else 0

def half(n,step,price):
    if type(n)!=int or n<=0:
        raise ValueError('invalid lot count')
    unit=positive(step)*positive(price)
    return n//2 if unit*(n//2)>=5 else 0

def raster(v,k,ok,grids):
    _,coin,day=k
    if coin=='ALLUSDT': return None,'index'
    if v=='OKX':
        s=ok.loc[coin]
        if s.day!=day or s.hour_step!=1: raise ValueError(k)
        return float(positive(s.factor)),'contract_proxy'
    g=grids.loc[(coin,day)]
    if not g.prior<day or g.step!=g.hour_step or g.tick!=g.hour_tick or not math.isfinite(g.step):
        return None,'unknown_grid'
    return float(positive(g.step)),'volume_proxy'

def replay():
    from independent85.reference import split
    from trend85 import signals
    import filters85
    rules=filters85.load()
    trend=signals()
    prices=inputs()
    batch,_=signals_ok()
    sig={('OKX',s.coin,str(s.day)):(s.stop,s.funding) for s in batch}
    for s in run50.setup(run50.inputs(),'funding','normal'):
        sig['Binance',s.coin,str(s.day)]=s.stop,s.funding
    ok=pd.read_csv(ROOT/'ok80/pre.csv').set_index('coin',verify_integrity=True)
    grids=pd.concat([pd.read_csv(ROOT/f'ok80/grid{i}.csv') for i in range(4)]).set_index(['coin','day'],verify_integrity=True)
    out=[]
    for venue in ['OKX','Binance']:
        for bp in [10,20]:
            cohort=pd.read_csv(ROOT/f'ok70/{venue}_both_{bp}.csv')
            for r in cohort.itertuples():
                k=venue,r.coin,r.day
                (end,fill,why),carry=sig[k]
                if not '2021-12-01'<=r.day<='2026-11-25' or end!=r.minutes or not 1<=end<=7200:
                    raise ValueError(k)
                px=prices[k][0]
                entry=float(px[0])
                final=entry*fill
                positive(final)
                part=None if pd.isna(r.partial) else int(r.partial)
                if part is not None and not 0<part<end: raise ValueError(k)
                step,method=raster(venue,k,ok,grids)
                sma,mom=trend[r.day]
                for share in [1,.5]:
                    limit=r.amount*share
                    n=size(limit,step,entry) if step else 0
                    record=dict(venue=venue,coin=r.coin,day=r.day,bp=bp,share=share,
                        negative=r.negative,sma=sma,mom=mom,verified=False,method=method,
                        target=limit,step=step,lots=n,planned=part is not None)
                    if not n:
                        out.append(dict(**record,status='small' if step else method))
                        continue
                    q=0
                    if part is not None:
                        q=half(n,step,px[part])
                        if q!=split(n,step,float(px[part])): raise ValueError('reference mismatch')
                    legs=[(end,n-q,final)]
                    if q: legs.append((part,q,px[part]))
                    amount=n*step*entry
                    paid=sum(z*step*p for j,z,p in legs)
                    funding=sum(z*step*entry*carry[j] for j,z,p in legs)
                    fees=(amount+paid)*bp/10000
                    net=amount-paid+funding-fees
                    if not math.isfinite(net) or amount>limit+1e-8 or not 0<=q<n: raise ValueError(k)
                    if q*2==n or part is None:
                        if abs(r.net*amount/r.amount-net)>1e-6: raise ValueError('control mismatch')
                    start=pd.Timestamp(r.day,tz='UTC').value//1000000
                    checks=[filters85.check(rules,venue,r.coin,start,'open',n*positive(step),entry)]
                    for minute,count,price in legs:
                        purpose='reduce' if minute!=end else 'close'
                        checks.append(filters85.check(rules,venue,r.coin,start+60000*minute,
                                                      purpose,count*positive(step),price))
                    record['verified']=all(c=='covered' for c in checks)
                    record['evidence']=next((c for c in checks if c!='covered'),'covered')
                    out.append(dict(**record,status='proxy' ,amount=amount,partial_lots=q,
                        end_lots=n-q,small_end=positive(step)*(n-q)*positive(final)<5,
                        fees=fees,funding=funding,net=net))
    return pd.DataFrame(out)

from acquire import COINS, MONTHS, archive
from collections import defaultdict
import pandas as pd
import numpy as np
from ref51 import pnl,breakeven

CAP=1000/6
ERAS={'early':('2022-01-29','2024-01-01'),'late':('2024-01-29','2026-12-01')}
TAKER=[('baseline',n,bp,0,0) for n in (5,15,30,60) for bp in (7,12,14,37)]
TAKER+=[('precursor',30,bp,0,0) for bp in (7,12,14,37)]+[('baseline',30,11,0,0)]
MAKER=[('maker',30,t,m,f) for t,m in [(12,8),(24,16),(11,0)] for f in (1,.5)]


def bars(coin,files):
    parts=[]
    for month in MONTHS:
        path,h=archive((coin,month))
        files.append((path.name,h))
        a=pd.read_csv(path,header=None,usecols=[0,1,2,3,4],names=['time','o','h','l','c'])
        a.index=pd.to_datetime(a.pop('time'),unit='us' if month>='2025-01' else 'ms')
        assert (a.index.strftime('%Y-%m')==month).all() and (a.values>0).all()
        assert (a.h>=a[['o','c']].max(axis=1)).all() and (a.l<=a[['o','c']].min(axis=1)).all()
        parts.append(a)
    d=pd.concat(parts)
    assert d.index.is_unique and d.index.is_monotonic_increasing
    grid=pd.date_range('2022-01-01','2026-12-01',freq='5min',inclusive='left')
    assert d.index.isin(grid).all()
    return d.reindex(grid)


def signals(d,threshold):
    close=d.c.values[2::3]
    w=np.lib.stride_tricks.sliding_window_view(np.rint(close*1e8),5)
    hit=(w.argmin(1)<w.argmax(1))&(100*w.max(1)>(100+threshold)*w.min(1))
    candidates=(np.flatnonzero(hit)+5)*3
    free=0
    chosen=[]
    good=np.isfinite(d.o.values)
    for i in candidates:
        if i>=free and i+15<len(d) and good[i-15:i+16].all():
            chosen.append(i)
            free=i+15
    return np.array(chosen,dtype=int),set(candidates)


def maker(bar,reference,buy):
    o,h,l,_=bar
    limit=reference*(.9995 if buy else 1.0005)
    return limit if (l<limit<o if buy else o<limit<h) else None


def account(d,ids,case):
    name,minutes,bp,mbp,fill=case
    tf,mf=bp/10000,mbp/10000
    a=d.values
    cash=CAP
    free=0
    eq=np.zeros(len(d))
    trades=[]
    both=0
    for s in ids:
        i=s+3
        j=i+minutes//5
        assert free<=i and j<len(d)
        if not fill:
            entry,exit=a[i,0],a[j,0]
            qty=cash/(1+tf)/entry
            value=qty*exit*(1-tf)
            assert abs(value-cash-pnl(cash,entry,exit,bp))<1e-8
            assert abs(breakeven(entry,exit)-10000*(exit-entry)/(exit+entry))<1e-8
            eq[free:i]=cash
            eq[i:j]=qty*a[i:j,3]
            end=j
        else:
            entry=maker(a[i],a[i-1,3],True)
            if entry is None:
                continue
            qty=cash*fill/((1+mf)*entry)
            idle=cash*(1-fill)
            eq[free:i]=cash
            eq[i:j]=idle+qty*a[i:j,3]
            ask=maker(a[j],a[j-1,3],False)
            sold=qty*fill if ask else 0
            both+=int(ask is not None)
            received=idle+sold*(ask or 0)*(1-mf)
            rest=qty-sold
            eq[j]=received+rest*a[j,3]
            value=received+rest*a[j+1,0]*(1-tf)
            end=j+1
        trades.append((d.index[end],value-cash,entry,qty))
        cash=value
        free=end
    eq[free:]=cash
    return eq,trades,both


def scores(eq,trades,both,capital):
    weeks=defaultdict(float)
    ps=[]
    for t,p,*_ in trades:
        weeks[t.strftime('%G-%V')]+=p
        ps.append(p)
    net=eq[-1]-capital
    assert abs(sum(ps)-net)<1e-6
    def drop(items):
        return net-sum(sorted((p for p in items if p>0),reverse=True)[:5])
    return len(ps),both,net,100*(1-eq/np.maximum.accumulate(np.maximum(capital,eq))).max(),drop(ps),drop(weeks.values())


def run():
    files,rows,confirmation=[],[],[]
    pools={}
    roots=defaultdict(list)
    for coin in COINS:
        frame=bars(coin,files)
        print(coin,'missing 5m',frame.o.isna().sum(),flush=True)
        for era,(start,end) in ERAS.items():
            d=frame.loc[(frame.index>=start)&(frame.index<end)]
            base,raw=signals(d,3)
            pre,_=signals(d,2)
            now=sum(i in raw for i in pre)
            later=sum(i not in raw and any(i+n in raw for n in (3,6,9,12)) for i in pre)
            confirmation.append((era,coin,len(pre),now,later,len(pre)-now-later))
            for case in TAKER+MAKER:
                ids=pre if case[0]=='precursor' else base
                key=(era,*case)
                eq,trades,both=account(d,ids,case)
                rows.append((*key,coin,*scores(eq,trades,both,CAP)))
                if key not in pools:
                    pools[key]=[np.zeros(len(d)),[],0]
                pools[key][0]+=eq
                pools[key][1].extend(trades)
                pools[key][2]+=both
                if case[2]==7:
                    r=d.o.values[ids+3+case[1]//5]/d.o.values[ids+3]
                    roots[(era,case[0],case[1])].append((len(r),np.log(r).sum()))
    for key,(eq,trades,both) in pools.items():
        rows.append((*key,'Mix',*scores(eq,trades,both,1000)))
    df=pd.DataFrame(rows,columns='era rule mins bp maker_bp fraction coin n asks net dd_pct no5 no5weeks'.split())
    df.to_csv('scores.csv',index=False,float_format='%.8f')
    pd.DataFrame(files,columns=['archive','sha256']).to_csv('manifest.csv',index=False)
    pd.DataFrame(confirmation,columns='era coin n immediate later none'.split()).to_csv('pre.csv',index=False)
    out=[]
    for key,parts in roots.items():
        def profit(fee):
            return sum(CAP*np.expm1(ret+n*np.log((10000-fee)/(10000+fee))) for n,ret in parts)
        lo,hi=-1000,1000
        for _ in range(60):
            mid=(lo+hi)/2
            if profit(mid)>0: lo=mid
            else: hi=mid
        out.append((*key,profit(0),mid))
    pd.DataFrame(out,columns='era rule mins gross break_even_bp'.split()).to_csv('edge.csv',index=False)
    orig=pd.read_csv('../re4145/scores.csv')
    for r in orig.query("rule=='ordered' and delay==15").itertuples():
        x=df[(df.era==r.era)&(df.rule=='baseline')&(df.mins==60)&(df.bp==r.bp)&(df.coin==r.coin)].iloc[0]
        assert x.n==r.n and abs(x.net-r.net)<1e-5,(r,x)

if __name__=='__main__':
    run()

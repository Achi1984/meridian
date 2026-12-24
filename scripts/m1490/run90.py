"""Offline only. Run from scripts/m1490. Times in UTC."""
import json,sys,math
from pathlib import Path
import pandas as pd
import numpy as np
from check1490.reference import stop

RULES=('momentum','pause','aligned','raw','stop','guard')

def eligible(r,rule):
    if rule in ('raw','stop','guard'):
        if r.age not in (14,30,60):
            return 0
        if rule=='guard' and (not math.isfinite(r.funding+r.oi) or (r.funding<0 and r.oi>0)):
            return 0
        return -1
    if r.age<30 or (r.phase=='flat' and rule!='momentum'):
        return 0
    if rule=='aligned' and r.momentum!={'up':1,'down':-1}[r.phase]:
        return 0
    return int(r.momentum)

def read(root,prefix):
    out={}
    for i in range(8):
        with (root/f'{prefix}{i}.jsonl').open() as f:
            for c,d,*values in map(json.loads,f):
                if d>='2026-11-26' or (c,d) in out:
                    raise ValueError((c,d))
                out[c,d]=values[-1]
    return out

def inputs(root,late,hour):
    rates=read(root,'extra')
    rates.update(read(late,'late'))
    paths=read(hour,'hour')
    x=pd.concat([pd.read_csv(p,float_precision='round_trip') for p in sorted(Path('../m1485').glob('panel????.csv'))])
    x=x[(x.status=='ok')&(x.age>=14)].sort_values(['day','volume','coin'],ascending=[True,False,True])
    if set(paths)!=set(zip(x.coin,x.day)) or len(paths)!=len(x):
        raise ValueError('incomplete manifest')
    rows=[]
    gaps=[]
    for r in x.itertuples():
        k=r.coin,r.day
        b=paths[k]
        if len(b)!=120 or not all(b):
            gaps.append((*k,'missing'))
            continue
        a=np.array(b)
        if (not np.isfinite(a).all() or a.min()<=0 or a[0,0]!=r.entry or
            (a[:,1]!=a.max(axis=1)).any() or (a[:,2]!=a.min(axis=1)).any()):
            gaps.append((*k,'invalid'))
            continue
        f=np.zeros(121)
        for h,_,rate,mark in rates[k]:
            if 0<h<=120:
                f[h]+=1000*rate*mark/r.entry
        if not math.isclose(f.sum(),10*r.paid,abs_tol=1e-8):
            raise ValueError(k)
        rows.append((r,a,f.cumsum()))
    pd.DataFrame(gaps,columns=['coin','day','reason']).to_csv('gaps.csv',index=False)
    return rows

def path(r,b,f,side,protected):
    # Opening marks include that hour's funding. Intrabar stops release
    # their slot at the next hourly boundary, before any new admissions.
    t=120
    px=r.exit
    if protected:
        trigger=r.entry*(90 if side>0 else 110)/100
        hit=np.flatnonzero(b[:,2]<=trigger if side>0 else b[:,1]>=trigger)
        check=stop(r.entry,side,b.tolist())
        if len(hit):
            t=int(hit[0])
            px=min(trigger,b[t,0]) if side>0 else max(trigger,b[t,0])
            if check is None or t!=check[0] or not math.isclose(check[1],px):
                raise ValueError((r.coin,r.day,side,check,t,px))
        elif check is not None:
            raise ValueError((r.coin,r.day,side,check))
    prices=np.r_[b[:t,0],px]
    if t<120:
        prices=np.r_[prices[:-1],b[t,0],px]
    paid=np.r_[f[:t+1],f[t]] if t<120 else f
    gross=side*(1000*(prices/r.entry-1)-paid)
    return gross,px/r.entry,t,side*f[t]

def simulate(rows,rule,fee=.7,omit=False):
    epoch=pd.Timestamp('2021-12-01')
    curve=np.zeros(24*1827+1)
    cursor=0
    equity=5000.
    cash_skips=0
    active={}
    trades=[]
    skipped=0
    for r,b,f in rows:
        if omit and r.day.startswith("2025"):
            continue
        side=eligible(r,rule)
        if not side:
            continue
        h=(pd.Timestamp(r.day)-epoch).days*24
        active={c:end for c,end in active.items() if end>h}
        if len(active)>=4 or r.coin in active:
            skipped+=1
            continue
        equity+=curve[cursor:h+1].sum()
        cursor=h+1
        if equity < (len(active)+1)*1000+fee:
            cash_skips+=1
            continue
        equity-=fee
        gross,ratio,t,paid=path(r,b,f,side,rule!='raw')
        active[r.coin]=h+len(gross)-1
        pnl=gross-fee
        pnl[-1]-=fee*ratio
        curve[h:h+len(gross)]+=np.diff(pnl,prepend=0.)
        trades.append(dict(rule=rule,coin=r.coin,day=r.day,age=r.age,phase=r.phase,
                           side=side,hour=t,paid=paid,fee=fee,net=pnl[-1]))
    z=pd.DataFrame(trades)
    eq=np.r_[5000.,5000+curve.cumsum()]
    peak=np.maximum.accumulate(eq)
    dd=100*(1-eq/peak).max()
    np.testing.assert_allclose(eq[-1]-5000,z.net.sum(),atol=1e-7)
    return z,dict(dd=dd,capacity_skips=skipped,cash_skips=cash_skips,min_equity=eq.min())

def trim(s):
    return s.sum()-s[s>0].nlargest(5).sum()

def metrics(z):
    weeks=pd.to_datetime(z.day).dt.to_period('W-SUN')
    return dict(n=len(z),stops=(z.hour<120).sum(),net=z.net.sum(),
                worst=z.net.min(),ex5trades=trim(z.net),ex5weeks=trim(z.groupby(weeks).net.sum()))

def main(rows):
    results=[]
    detail=[]
    for rule in RULES:
        for omit in (False,True):
            for fee in (.7,1.4):
                z,stats=simulate(rows,rule,fee,omit)
                results.append(dict(rule=rule,omit=omit,bps=fee*10,**metrics(z),**stats))
                if not omit and fee==.7:
                    detail.append(z)
    tab=pd.DataFrame(results)
    print(tab.round(2).to_string(index=False))
    tab.to_csv('results.csv',index=False,float_format='%.6f')
    z=pd.concat(detail,ignore_index=True)
    for k in ('age','phase','side'):
        z.groupby(['rule',k]).agg(n=('net','size'),net=('net','sum'),
                                  worst=('net','min')).to_csv(k+'.csv',float_format='%.6f')
    z.groupby(['rule',z.day.str[:4].rename('year')]).net.sum().unstack().to_csv('years.csv',float_format='%.6f')
    z.to_csv('ledger.csv',index=False,float_format='%.8f')
    for rule,v in z.groupby('rule'):
        v.to_csv('trades_'+rule+'.csv',index=False,float_format='%.8f')

if __name__=='__main__':
    main(inputs(*map(Path,sys.argv[1:])))

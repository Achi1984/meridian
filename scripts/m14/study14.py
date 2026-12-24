"""Exploratory offline analysis. No orders, account APIs or schedules."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from decimal import Decimal
from independent14.reference import entry
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'m13/ok95').exists(): ROOT=ROOT/'m13'
sys.path.insert(0,str(ROOT/'ok95'))
from inputs95 import load,size,weekly,holm,test_matrix
from study95 import save

def signal(p,stop,side):
    if side not in ('short','long') or len(p)!=7201 or not np.isfinite(p).all() or min(p)<=0:
        raise ValueError('bad path')
    if side=='short' and stop is None: return None
    limit=Decimal(str(p[0]))*Decimal('1.05')
    for j in range(stop if side=='short' else 1,1441):
        x=Decimal(str(p[j]))
        if (x>=limit if side=='long' else x<=limit): return j+1
    return None

def settle(p,carry,start,side,step):
    qty=size(25,step,p[start])*step
    if not qty: return None
    sign=1 if side=='long' else -1
    threshold=Decimal(str(p[start]))*(Decimal('.9') if sign==1 else Decimal('1.1'))
    end=7200
    hit=False
    for j in range(start+1,7200):
        if sign*(Decimal(str(p[j]))-threshold)<=0:
            end=j+1
            hit=True
            break
    amount=p[start]*qty
    gross=sign*qty*(p[end]-p[start])
    funding=-sign*qty*p[0]*(carry[end]-carry[start])
    fee=(amount+p[end]*qty)*.001
    return dict(start=start,end=end,hit=hit,amount=amount,gross=gross,funding=funding,
                fee=fee,net=gross+funding-fee,double=gross+funding-2*fee,
                small_end=p[end]*qty<5)

def run():
    base,_,raw,sig=load()
    mix=base[base.bp==10]
    if len(mix)!=158: raise ValueError('universe')
    rows=[]
    for r in mix.itertuples():
        k=r.venue,r.coin,r.day
        (t,_,why),carry=sig[k]
        stop=int(t) if why=='stop' else None
        p=raw[k][0][:7201]
        for side in ['short','long']:
            j=signal(p,stop,side)
            if j!=entry(p.tolist(),stop,side): raise ValueError('independent mismatch')
            outcome=settle(p,carry,j,side,r.step) if j else None
            reason='taken' if outcome else 'small' if j else 'none'
            d=pd.Timestamp(r.day)+pd.Timedelta(minutes=j or 0)
            rows.append(dict(venue=r.venue,coin=r.coin,day=r.day,side=side,stop=stop,
                             cause=reason,entry_day=str(d.date()) if j else None,**(outcome or {})))
    a=pd.DataFrame(rows)
    for i in [0,100,200,300]: save(a.iloc[i:i+100],f'ledger{i}')
    stats=[];vectors=[]
    for side in ['short','long']:
        b=a[a.side==side]
        for venue in ['total','Binance','OKX']:
            g=b if venue=='total' else b[b.venue==venue]
            h=g[g.cause=='taken']
            w=weekly(h.entry_day,h.net)
            wd=weekly(h.entry_day,h.double)
            if venue=='total': vectors.append(w)
            stats.append(dict(side=side,venue=venue,universe=len(g),small=(g.cause=='small').sum(),
                n=len(h),wins=(h.net>0).sum(),stops=h.hit.sum(),gross=h.gross.sum(),fees=h.fee.sum(),
                funding=h.funding.sum(),net=h.net.sum(),double=h.double.sum(),stress=wd.sum()-sum(sorted(wd.clip(min=0))[-5:]),
                small_end=int(h.small_end.sum()),net2026=h.loc[h.entry_day>='2026','net'].sum()))
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok100/family.csv')[['id','p']]
    if len(history)!=136: raise ValueError('history')
    fam=pd.concat([history,pd.DataFrame(dict(id=['14.03','14.04'],p=p))],ignore_index=True)
    fam['holm138']=holm(fam.p.to_numpy())
    out=pd.DataFrame(stats)
    out.loc[out.venue=='total',['t','p','holm138']]=np.column_stack([t,p,fam.holm138.tail(2)])
    save(fam,'family');save(out,'results')
    print(out.round(3).to_string(index=False))
if __name__=='__main__': run()

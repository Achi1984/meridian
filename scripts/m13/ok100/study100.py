"""M13.96-100, frozen offline experiment #2402."""
from contextlib import chdir
from pathlib import Path
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ok95'))
from inputs95 import KEY,features,load,weekly,test_matrix,holm,portfolio,half
from study95 import evaluate,save
from gates95 import funding_ok
from profiles100 import panel,report
from budget100 import cap

def shared(f,raw,sig):
    limits=cap(f,raw)
    rows=[]
    for r in f.itertuples():
        k=r.venue,r.coin,r.day
        (end,fill,_),carry=sig[k]
        entry=raw[k][0][0]
        n=limits[k]
        q=0
        if n and pd.notna(r.partial):
            q=half(n,r.step,raw[k][0][int(r.partial)])
        parts=[(end,n-q,entry*fill)]
        if q: parts.append((int(r.partial),q,raw[k][0][int(r.partial)]))
        cost=sum(z*r.step*p for j,z,p in parts)
        cash=sum(z*r.step*entry*carry[j] for j,z,p in parts)
        amount=entry*r.step*n
        net=amount-cost+cash-(amount+cost)*r.bp/10000
        if n==r.lots and abs(net-r.net)>1e-6: raise ValueError(k)
        rows.append(dict(venue=r.venue,coin=r.coin,day=r.day,step=r.step,partial=r.partial,
            minutes=end,amount=amount,partial_lots=q,end_lots=n-q,lots=n,net=net,
            reference=r.net,reason='take' if n else 'budget',small=(n-q)*r.step*entry*fill<5))
    return pd.DataFrame(rows)

def run(dataset):
    base,vols,raw,sig=dataset
    with chdir(ROOT/'ok95'): pre=features(vols)
    f=base.merge(pre,on=KEY,how='left',validate='many_to_one')
    report(panel(f[f.bp==10],vols,raw,ROOT),save)
    rows=[]; vectors=[]; log=[]
    for bp,g in f.groupby('bp'):
        combined=evaluate(g,vols,raw,sig,'93')
        reject=(combined.reason=='take')&~combined.forecast.map(funding_ok)
        combined.loc[reject,'reason']='funding'
        combined.loc[reject,'net']=0
        for mode,a in [('base',evaluate(g,vols,raw,sig,'base')),('98',shared(g,raw,sig)),('99',combined)]:
            active=a[a.reason=='take']
            record=portfolio(mode,bp,active,raw,sig)
            w=weekly(active.day,active.net)
            record.update(ex5=w.sum()-sum(sorted(w.clip(min=0))[-5:]),
                          y2026=active.loc[active.day>='2026-01-01','net'].sum(),
                          small=active.small.sum(),delta=a.net.sum()-a.reference.sum(),
                          nominal=active.amount.sum())
            rows.append(record)
            if mode!='base':
                if bp==10: vectors.append(w)
                changed=a[(a.net-a.reference).abs()>1e-7]
                log.append(changed.assign(mode=mode,bp=bp)[KEY+['mode','bp','reason','net','reference']])
    out=pd.DataFrame(rows)
    ctrl=out[out.name=='base'].set_index('bp')
    prior=pd.read_csv(ROOT/'ok95/results.csv').query("name=='base'").set_index('bp')
    if not np.allclose(ctrl[['net','dd','ex5']],prior[['net','dd','ex5']],rtol=0,atol=1e-6):
        raise ValueError('control')
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok95/family.csv')[['id','p']]
    if len(history)!=134: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=['100-98','100-99'],p=p))],ignore_index=True)
    fam['holm136']=holm(fam.p.to_numpy())
    out.loc[(out.bp==10)&(out.name!='base'),['t','p','holm136']]=np.column_stack([t,p,fam.holm136.tail(2)])
    for name,g in out.groupby('name'):
        pair=g.set_index('bp')
        better=(pair.at[10,'net']>ctrl.at[10,'net'] and pair.at[20,'ex5']>ctrl.at[20,'ex5'] and
                (pair.dd<=ctrl.dd).all())
        out.loc[g.index,'priority']=bool(better)
    save(out,'results'); save(fam,'family'); save(pd.concat(log),'changes')

if __name__=='__main__': run(load())

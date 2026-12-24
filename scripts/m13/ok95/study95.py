"""Frozen historical comparison #2399. No broker code."""
from statistics import median
import numpy as np
import pandas as pd
from inputs95 import features,ROOT,KEY,load,portfolio,START,weekly,test_matrix,holm,size,half
from gates95 import liquid,scaled,choose,funding_ok
from independent95.reference import choose as independent
MODES=['base','91','92','93','94','all']

def save(data,name):
    pd.DataFrame(data).to_csv(name+'.csv',index=False,float_format='%.11g')

def evaluate(f,vols,raw,sig,mode):
    rows=[]; queue=[]
    for r in f.itertuples():
        k=r.venue,r.coin,r.day
        vol=vols[k]
        (end,fill,_),carry=sig[k]
        start=(pd.Timestamp(r.day)-START).days*1440
        if end!=r.minutes or not 1<=end<=7200: raise ValueError(k)
        px=raw[k][0]
        recent=median(vol[-5:])
        reason='take'
        n=int(r.lots)
        if mode in ('91','all') and not liquid(vol,r.amount):
            reason='volume'
        if mode in ('93','all') and reason=='take':
            target=scaled(vol,r.target,r.rv)
            n=size(target,r.step,px[0]) if target else 0
            if n==0: reason='size'
        if mode in ('94','all') and reason=='take' and not funding_ok(r.forecast):
            reason='funding'
        if n>r.lots: raise ValueError('increased exposure')
        q=0
        if pd.notna(r.partial) and n:
            q=half(n,r.step,px[int(r.partial)])
        parts=[(end,n-q,px[0]*fill)]
        if q: parts.append((int(r.partial),q,px[int(r.partial)]))
        amount=n*r.step*px[0]
        paid=sum(z*r.step*p for j,z,p in parts)
        cash=sum(z*r.step*px[0]*carry[j] for j,z,p in parts)
        net=amount-paid+cash-(amount+paid)*r.bp/10000
        if n==r.lots and abs(net-r.net)>1e-6: raise ValueError('control')
        if reason=='take':
            queue.append((len(rows),r.coin,r.venue,int(start),int(start+end),float(recent)))
        actual=sum(z*carry[min(j,1440)] for j,z,p in parts)/n if n else np.nan
        rows.append(dict(venue=r.venue,coin=r.coin,day=r.day,step=r.step,partial=r.partial,
                         minutes=end,amount=amount,partial_lots=q,end_lots=n-q,lots=n,net=net,
                         reference=r.net,reason=reason,recent=recent,earlier=median(vol[:-5]),
                         forecast=r.forecast,actual=actual,rv=r.rv,small=(n-q)*r.step*px[0]*fill<5))
    a=pd.DataFrame(rows)
    if mode in ('92','all'):
        keep=choose(queue)
        if keep!=independent(queue): raise ValueError('Claude mismatch')
        a.loc[(a.reason=='take')&~a.index.isin(keep),'reason']='overlap'
    a.loc[a.reason!='take','net']=0
    return a

def run(dataset):
    base,vols,raw,sig=dataset
    pre=features(vols)
    if len(pre)!=158: raise ValueError('features')
    data=base.merge(pre,on=KEY,how='left',validate='many_to_one',indicator=True)
    if not data._merge.eq('both').all(): raise ValueError('missing rows')
    results=[]; vectors=[]; skipped=[]; chunks=[]; funding=[]
    for bp,f in data.groupby('bp'):
        for mode in MODES:
            a=evaluate(f,vols,raw,sig,mode)
            active=a[a.reason=='take']
            record=portfolio(mode,bp,active,raw,sig)
            w=weekly(active.day,active.net)
            record.update(ex5=w.sum()-sum(sorted(w.clip(min=0))[-5:]),
                          y2026=active.loc[active.day>='2026-01-01','net'].sum(),
                          small=active.small.sum(),delta=a.net.sum()-a.reference.sum(),
                          nominal=active.amount.sum())
            results.append(record)
            for reason,g in a.groupby('reason'):
                skipped.append(dict(bp=bp,mode=mode,reason=reason,n=len(g),baseline=g.reference.sum(),
                                    change=g.net.sum()-g.reference.sum()))
            if bp==10 and mode!='base': vectors.append(w)
            if bp==10 and mode=='base':
                for (v,full),g in a.groupby(['venue',a.minutes>=1440]):
                    b=g.dropna(subset=['forecast'])
                    funding.append(dict(venue=v,full=full,n=len(g),known=len(b),
                        forecast_bp=b.forecast.mean()*1e4,actual_bp=b.actual.mean()*1e4,
                        mae_bp=(b.forecast-b.actual).abs().mean()*1e4,
                        flagged=(b.forecast<=-.005).sum(),costly=(b.actual<=-.005).sum(),
                        caught=((b.forecast<=-.005)&(b.actual<=-.005)).sum()))
            chunks.append(a.assign(mode=mode,bp=bp)[KEY+['mode','bp','reason','reference','net','recent','earlier','actual']])
    out=pd.DataFrame(results)
    prior=pd.read_csv(ROOT/'ok90/risk.csv').query("name=='Mix'")
    if not np.allclose(out[out.name=='base'][['net','dd','ex5']],prior[['net','dd','ex5weeks']],atol=1e-6,rtol=0):
        raise ValueError('M13.90 reconciliation')
    t,p=test_matrix(np.column_stack(vectors))
    history=pd.read_csv(ROOT/'ok85/family.csv')[['id','p']]
    if len(history)!=129: raise ValueError('family')
    fam=pd.concat([history,pd.DataFrame(dict(id=['95-'+m for m in MODES[1:]],p=p))],ignore_index=True)
    fam['holm134']=holm(fam.p.to_numpy())
    out.loc[(out.bp==10)&(out.name!='base'),['t','p','holm134']]=np.column_stack([t,p,fam.holm134.tail(5)])
    ctrl=out[out.name=='base'].set_index('bp')
    for name,g in out.groupby('name'):
        pair=g.set_index('bp')
        better=(pair.at[10,'net']>ctrl.at[10,'net'] and pair.at[20,'ex5']>ctrl.at[20,'ex5'] and
                (pair.dd<=ctrl.dd).all())
        out.loc[g.index,'priority']=bool(better)
    save(out,'results'); save(fam,'family'); save(skipped,'changes'); save(funding,'funding')
    ledger=pd.concat(chunks,ignore_index=True)
    for i in range(0,len(ledger),180):
        save(ledger.iloc[i:i+180],f'detail{i//180:02}')
    print(out.round(3).to_string(index=False))

if __name__=='__main__': run(load())

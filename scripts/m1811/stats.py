"""Frozen M18.11–20 tests and descriptive panels, see GitHub #2551."""
from phase import read,guard,H
from pathlib import Path
import numpy as np
import pandas as pd

def monday(q):
    return q.day-pd.to_timedelta(q.day.dt.weekday,unit='D')

def holm(p):
    p=np.asarray(p); order=np.argsort(p)
    ans=np.ones(len(p))
    ans[order]=np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    return ans

def stress(q):
    y=q.pnl
    w=y.groupby(q.week).sum()
    a=~q.week.isin(w[w>0].nlargest(5).index)
    t=~q.index.isin(y[y>0].nlargest(10).index)
    return len(y),y.sum(),y[a].sum(),y[t].sum(),y[a&t].sum()

def make_matrix(q,l,b):
    w=pd.date_range(*[('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')][b],freq='W-MON')
    assert q.week.isin(w).all() and l.week.isin(w).all()
    cols={}
    for h in H:
        x=q[q.h==h].copy()
        for side in ['L','S']:
            labels={'direction':(x.long if side=='L' else x.short).where(x.covered),
                    'keep':(~x.pause).where(x.covered)}
            for name in ['speed','accel','volume','rotation','funding','oi','liq','BTC','ETH','lead']:
                labels[name]=(x[name]>0).where(x[name].notna())
            for name,flag in labels.items():
                for state in [1,0]:
                    z=x.loc[flag==bool(state)].groupby('week')[side]
                    key=f'{h}.{side}.signal.{name}.'
                    cols[key+'sum'+str(state)]=z.sum().reindex(w,fill_value=0)
                    cols[key+'n'+str(state)]=z.count().reindex(w,fill_value=0)
            z=l[(l.h==h)&(l.s==(1 if side=='L' else -1))&(l.cost==1)]
            for rule,name in [(1,'direction'),(2,'keep')]:
                for tag,r in [(1,rule),(0,0)]:
                    key=f'{h}.{side}.account.{name}.'
                    cols[key+'sum'+str(tag)]=z[z.rule==r].groupby('week').pnl.sum().reindex(w,fill_value=0)
                    cols[key+'n'+str(tag)]=np.ones(len(w))
    return pd.DataFrame(cols,index=w)

def resample(m,b,N=100000):
    a=m.to_numpy();n=len(m)
    assert a.shape==((109,153)[b],560) and np.isfinite(a).all()
    names=[c.split('.')[:4] for c in m.columns[::4]]
    def diff(x):
        with np.errstate(divide='ignore',invalid='ignore'):
            return x[...,::4]/x[...,1::4]-x[...,2::4]/x[...,3::4]
    sums=a.sum(axis=0);obs=diff(sums)
    sims=np.empty((N,len(names)))
    rng=np.random.default_rng(1811+b)
    for i in range(0,N,2000):
        guard()
        k=min(2000,N-i)
        idx=((rng.integers(n,size=(k,(n+3)//4,1))+np.arange(4))%n).reshape(k,-1)[:,:n]
        mat=np.zeros((k,n));np.add.at(mat,(np.arange(k)[:,None],idx),1)
        sims[i:i+k]=diff(mat@a)
    rows=[]
    for i,(h,side,kind,key) in enumerate(names):
        x=sims[:,i];x=x[np.isfinite(x)]
        v,u,c,d=sums[4*i:4*i+4]
        p=1.;lo=hi=np.nan
        if len(x)>=.99*N and np.ptp(x)>1e-14 and min((a[:,4*i+1]>0).sum(),(a[:,4*i+3]>0).sum())>=10:
            lo,hi=np.percentile(x,[2.5,97.5])
            p=(1+np.sum(abs(x-obs[i])>=abs(obs[i])-1e-12))/(1+len(x))
        rows.append([b,int(h),side,kind,key,u,d,v/u if u else np.nan,c/d if d else np.nan,obs[i],lo,hi,p])
    return rows

def inference(matrices,N=100000):
    rows=[]
    for b,m in enumerate(matrices):rows.extend(resample(m,b,N))
    t=pd.DataFrame(rows,columns='block h side unit gate n1 n0 mean1 mean0 delta lo hi p'.split())
    assert len(t)==280
    t['holm']=holm(t.p)
    return t

def run():
    guard()
    x=read('panel.csv',parse_dates=['day'])
    q=x.merge(read('../s18/extra.csv'),on=['id','h'],how='left',validate='1:1')
    q=q.merge(read('../l18/liq.csv',parse_dates=['day']),on=['day','h'],how='left',validate='m:1')
    q['week']=monday(q)
    l=pd.concat([read(f'{h}/ledger18.csv').assign(h=h) for h in H],ignore_index=True)
    l=l.merge(q[['id','h','block','week','covered','stage','long','short','pause']],on=['id','h','block'],validate='m:1')
    assert not l.duplicated(['id','s','h','cost','rule']).any()
    assert l.loc[(l.rule==1)&(l.s==1),'long'].all() and l.loc[(l.rule==1)&(l.s==-1),'short'].all()
    assert not l.loc[l.rule==2,'pause'].any()
    a=pd.concat([read(f'{h}/account.csv').assign(h=h) for h in H],ignore_index=True)
    base=read('../v44/account_results.csv').query('rule==0')
    ac=[]
    for r in a[a.m<0].itertuples():
        g=l[(l.block==r.block)&(l.s==r.s)&(l.cost==r.cost)&(l.rule==r.rule)&(l.h==r.h)]
        result=stress(g)
        assert np.isclose(result[1],r.net) and result[0]==r.n
        orig=base[(base.block==r.block)&(base.s==r.s)&(base.cost==r.cost)].iloc[0]
        if r.rule==0:assert np.isclose(r.net,orig.total) and np.isclose(r.dd,orig.dd) and r.n==orig.trades
        ac.append([r.block,r.h,r.s,r.cost,r.rule,*result,r.dd,r.net-orig.total,(~g.covered).sum(),g.loc[~g.covered,'pnl'].sum()])
    acct=pd.DataFrame(ac,columns='block h s cost rule trades net no5w no10 both dd delta fallback fallback_pnl'.split())
    assert len(acct)==120
    acct.to_csv('results.csv',index=False)
    q['rise']=q.speed>0
    q.groupby(['block','h']).agg(events=('id','size'),days=('day','nunique'),breadth=('covered','sum'),vol=('volume','count'),rot=('rotation','count'),lead=('lead','count'),fund=('funding','count'),oi=('oi','count'),liq=('liq','count'),ended=('gone','sum')).to_csv('coverage.csv')
    q.groupby(['block','h','stage']).agg(n=('id','size'),days=('day','nunique'),L=('L','mean'),L2=('L2','mean'),S=('S','mean'),S2=('S2','mean'),speed=('speed','mean'),accel=('accel','mean')).to_csv('stages.csv')
    q.groupby(['block','h','band','stage']).agg(n=('id','size'),L=('L','mean'),S=('S','mean')).to_csv('bands.csv')
    # Bybit journals always use original fills and sizes. No hypothetical seat replacement.
    j=read('../m18m15/trades.csv',parse_dates=['day'])
    original=pd.concat([read(f'../m18m15/ledger_{k}.csv',parse_dates=['day']).assign(strategy=f'M15.{k}') for k in (70,71)],ignore_index=True)
    assert (j[['strategy','day','coin']].values==original[['strategy','day','coin']].values).all()
    assert np.allclose(j.pnl,original.net)
    j['side']=original.side
    j=j.merge(read('market.csv',parse_dates=['day']),on='day',how='left')
    assert len(j)==390*5 and j.stage.notna().all()
    j['block']=(j.day.dt.year>=2024).astype(int);j['week']=monday(j)
    j.groupby(['strategy','block','h','stage']).agg(n=('pnl','size'),net=('pnl','sum'),avg=('pnl','mean')).to_csv('byphase.csv')
    jj=[]
    for keys,u in j.groupby(['strategy','block','h']):
        for rule,mask in [('base',u.day.notna()),('direction',u.long.where(u.side==1,u.short)),('keep',~u.pause)]:
            jj.append([*keys,rule,*stress(u[mask]),(~u.covered).sum()])
    pd.DataFrame(jj,columns='strategy block h rule n net no5w no10 both missing'.split()).to_csv('bybit.csv',index=False)
    mats=[]
    for b in (0,1):
        m=make_matrix(q[q.block==b],l[l.block==b],b)
        guard()
        m.to_csv(f'weekly{b}.csv',index_label='week',float_format='%.15g')
        mats.append(m)
    t=inference(mats)
    t.to_csv('tests.csv',index=False)
    print(t.nsmallest(5,'p').round(5).to_string(index=False))
    print('Significant',len(t[t.holm<.05]))
if __name__=='__main__':guard();run()

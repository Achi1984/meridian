"""M18.01–10. Run from the M13.44 workspace with the named inputs."""
from features import guard
import numpy as np
import pandas as pd

def read(path,**kw):
    guard()
    return pd.read_csv(path,**kw)

def week(df):
    return df.day-pd.to_timedelta(df.day.dt.weekday,unit='D')

def holm(p):
    ix=np.argsort(p)
    out=np.ones(len(p))
    out[ix]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[ix]*np.arange(len(p),0,-1)))
    return out

def stress(q):
    y=q.pnl
    w=y.groupby(q.wk).sum()
    a=~q.wk.isin(w[w>0].nlargest(5).index)
    t=~q.index.isin(y[y>0].nlargest(10).index)
    return [len(y),y.sum(),y[a].sum(),y[t].sum(),y[a&t].sum()]

def aggregate(frame,fields):
    rows=[]
    for keys,q in frame.groupby(fields):
        rows.append([*keys,*stress(q)])
    return pd.DataFrame(rows,columns=fields+['trades','total','no5w','no10','both'])

def extremes(frame,fields):
    rows=[]
    for keys,q in frame.groupby(fields):
        y=q.groupby('wk').pnl.sum()
        for tag,z in [('best',y.nlargest(5)),('worst',y.nsmallest(5))]:
            for w,v in z.items():
                k=q[q.wk==w]
                rows.append([*keys,tag,w,len(k),v,*k[['B','V','R','C','E','F','oi']].mean().tolist()])
    return pd.DataFrame(rows,columns=fields+['tail','week','n','net','B','V','R','C','E','F','oi'])

def bootstrap(q,ledger,b,N=100000):
    W=pd.date_range(*[('2021-11-29','2023-12-25'),('2024-01-01','2026-11-30')][b],freq='W-MON')
    assert q.wk.isin(W).all() and ledger.wk.isin(W).all()
    n=len(W)
    names=[];cols=[]
    def add(ser):
        return ser.groupby(ser.index).sum().reindex(W,fill_value=0).to_numpy()
    for side in ['L','S']:
        gates={'direction':q.long if side=='L' else q.short,'keep':~q.pause,
               'B':q.B>.5,'V':q.V>1,'R':q.R>0,'C':q.C>0,'E':q.E>0,
               'E>C':q.E>q.C,'F':(q.F>0).where(q.F.notna()),'O':(q.oi>0).where(q.oi.notna())}
        for key,mask in gates.items():
            names.append((b,side,'signal',key))
            for val in [True,False]:
                sub=q[mask==val].set_index('wk')[side]
                cols.extend([add(sub),add(sub*0+1)])
        z=ledger[(ledger.s==(1 if side=='L' else -1))&(ledger.cost==1)]
        for rule,key in [(1,'direction'),(2,'keep')]:
            names.append((b,side,'account',key))
            for r in (rule,0):
                cols.extend([add(z[z.rule==r].set_index('wk').pnl),np.ones(n)])
    A=np.array(cols).T
    guard()
    names4=['.'.join([side,unit,gate,tag]) for _,side,unit,gate in names for tag in ('sum1','n1','sum0','n0')]
    pd.DataFrame(A,index=W,columns=names4).to_csv('matrix%d.csv'%b,index_label='week',float_format='%.14g')
    return resample(A,names,b,N)

def resample(A,names,b,N=100000):
    n=len(A)
    def diff(x):
        with np.errstate(divide='ignore',invalid='ignore'):
            return x[...,::4]/x[...,1::4]-x[...,2::4]/x[...,3::4]
    sums=A.sum(axis=0);obs=diff(sums)
    sims=np.empty((N,len(names)))
    rng=np.random.default_rng(1801+b)
    for i in range(0,N,2000):
        guard()
        k=min(2000,N-i)
        idx=((rng.integers(n,size=(k,(n+3)//4,1))+np.arange(4))%n).reshape(k,-1)[:,:n]
        mat=np.zeros((k,n));np.add.at(mat,(np.arange(k)[:,None],idx),1)
        sims[i:i+k]=diff(mat@A)
    rows=[]
    for i,name in enumerate(names):
        x=sims[:,i];x=x[np.isfinite(x)]
        a,m,c,l=sums[i*4:i*4+4]
        p=1.;lo=hi=np.nan
        if len(x)>=.99*N and min((A[:,4*i+1]>0).sum(),(A[:,4*i+3]>0).sum())>=10:
            lo,hi=np.percentile(x,[2.5,97.5])
            p=(1+np.sum(abs(x-obs[i])>=abs(obs[i])-1e-12))/(1+len(x))
        rows.append([*name,m,l,a/m if m else np.nan,c/l if l else np.nan,obs[i],lo,hi,p])
    return rows

def study():
    q=read('events18.csv',parse_dates=['day']).merge(read('../m18oi/oi.csv')[['id','oi']],on='id',how='left',validate='1:1')
    q['wk']=week(q)
    l=read('ledger18.csv').merge(q,on=['block','id'],validate='m:1')
    a=read('accounts18.csv')
    old=pd.concat([read(i+'.csv') for i in ['first','second']])
    for r in a[a.m>=0].itertuples():
        t=old[(old.b==r.block)&(old.s==r.s)&(old.cost==r.cost)&(old.m==r.m)&(old.h==120)&(old['mode']==0)].iloc[0]
        assert abs(r.net-t.ret)<.001 and abs(r.dd-t.dd)<.00001 and r.n==t.n
    k=['block','s','cost','rule']
    stressout=aggregate(l,k).merge(a[a.m<0],on=k,validate='1:1')
    assert len(stressout)==24 and np.allclose(stressout.total,stressout.net) and (stressout.trades==stressout.n).all()
    stressout.drop(columns=['net','n','m']).to_csv('account_results.csv',index=False)
    base=l[(l.rule==0)&(l.cost==1)]
    extremes(base,['block','s']).to_csv('weeks.csv',index=False)
    m=read('market.csv',parse_dates=['day'])
    j=read('../m18m15/trades.csv',parse_dates=['day']).merge(m,on='day',how='left',validate='m:1')
    assert len(j)==390 and j.B.notna().all()
    j['wk']=week(j);j['block']=(j.day.dt.year>=2024).astype(int);j['F']=j['oi']=np.nan
    aggregate(j,['strategy','block']).to_csv('bybit.csv',index=False)
    extremes(j,['strategy','block']).to_csv('bybitweeks.csv',index=False)
    rows=[]
    for b in (0,1):
        rows.extend(bootstrap(q[q.block==b],l[l.block==b],b))
    t=pd.DataFrame(rows,columns='block side unit gate n1 n0 mean1 mean0 delta lo hi p'.split())
    assert len(t)==48
    t['holm']=holm(t.p)
    t.to_csv('tests.csv',index=False)
    parts=[]
    for side in ['L','S']:
        for name,flag in [('base',q.id>=0),('direction',q.long if side=='L' else q.short),('keep',~q.pause)]:
            for field in ['band','phase','gone']:
                for (b,g),z in q[flag].groupby(['block',field]):
                    parts.append([b,side,name,field,g,len(z),z[side].mean(),z[side+'2'].mean()])
    pd.DataFrame(parts,columns='block side rule field group n net doubled'.split()).to_csv('segments.csv',index=False)
    print(t[t.gate.isin(['direction','keep'])].round(5).to_string(index=False))
    print(t.nsmallest(4,'p').round(5))
    print(q[['F','oi']].count())
if __name__=='__main__':study()

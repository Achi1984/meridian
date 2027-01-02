"""#3939. Independent dollar accounting, UTC. No imports from older engines."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
from scipy.optimize import minimize

def trade(old,wealth,w,c):
    if min(w)<0 or sum(w)>1+1e-10 or wealth<=0:
        raise ValueError('allocation')
    net=wealth
    for _ in range(10):
        net=wealth-c*np.abs(w*net-old).sum()
    return w*net,net-wealth

def stats(nav):
    a=np.r_[1000.,nav]
    return dict(end=round(a[-1],2),dd=round(100*min(a/np.maximum.accumulate(a)-1),3))

def prices(coins):
    idx=pd.date_range('2020-12-23','2026-12-31')
    data=[]
    for symbol in coins:
        p=Path('data',symbol+'.csv')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=prior['sha256'][str(p)]:
            raise ValueError(symbol)
        a=pd.read_csv(p,header=None,parse_dates=[0],index_col=0)
        if not idx.equals(a.index) or not np.isfinite(a.values).all() or a.min().min()<=0:
            raise ValueError(symbol)
        data.append(a)
    return [pd.concat([x[i] for x in data],axis=1,keys=coins) for i in [1,2]]

def schedule(cl):
    btc=cl.BTC
    fast=cl>cl.rolling(50).mean()
    pool=fast.iloc[:,1:]
    width=pool.sum(axis=1)
    slow=btc.rolling(200).mean()
    bull=btc>slow
    stop=(btc<slow)&(slow<slow.shift(28))
    mom=cl.pct_change(60)
    cut=(btc>btc.shift(7))&(width<width.shift(7))
    journal=Path('../ttf90/weekly.csv')
    if hashlib.sha256(journal.read_bytes()).hexdigest()!=json.loads(Path('../ttf90/results.json').read_text())['journal_sha256']:
        raise ValueError('journal')
    j=pd.read_csv(journal,index_col=0,parse_dates=[0])
    hot=(j.fund7>0)&(j.oi7>0)
    if not hot.equals(j.funding) or not j.index.equals(pd.date_range('2022-01-03','2026-12-31',freq='W-MON')):
        raise ValueError('alerts')
    orders={}
    for m in hot.index:
        t=m-pd.Timedelta(days=1)
        w=cl.loc[t]*0.
        broad=width[t]>=3
        if not stop[t] and (bull[t] or (broad and fast.BTC[t])):
            w.BTC=.5
            if bull[t] and broad:
                k=mom.loc[t,pool.columns[pool.loc[t]]].idxmax()
                w[k if mom.loc[t,k]>mom.BTC[t] else 'BTC']+=.5
        orders[m]=(w*(.5 if hot[m] else 1)).values
        for offset in range(1,7):
            d=t+pd.Timedelta(days=offset)
            if cut.get(d,False):
                orders[m+pd.Timedelta(days=offset)]=None
                break
    return orders

def run(op,cl,orders,bp,lag):
    c=bp/10000
    holdings=np.zeros(cl.shape[1])
    nav=1000.
    path={}
    for day in cl.loc['2022':].index:
        start=op.loc[day].values
        prev=cl.loc[day-pd.Timedelta(days=1)].values
        opening=holdings*(start/prev)
        nav+=(opening-holdings).sum()
        t=day-pd.Timedelta(days=lag)
        if t in orders:
            if orders[t] is None:
                opening*=.5
                nav-=c*sum(opening)
            else:
                opening,charge=trade(opening,nav,orders[t],c)
                nav+=charge
        holdings=opening*(cl.loc[day].values/start)
        nav+=(holdings-opening).sum()
        if day==cl.index[-1]:
            nav-=c*sum(holdings)
        path[day]=nav
    return pd.Series(path)

def kelly(x):
    if not np.isfinite(x).all() or x.min()<=-1 or len(x)!=26:
        raise ValueError('sample')
    f=lambda w:-np.log1p(x@w).mean()
    grad=lambda w:-(x/(1+x@w)[:,None]).mean(axis=0)
    n=x.shape[1]
    result=minimize(f,np.zeros(n),jac=grad,bounds=[(0,1)]*n,method='SLSQP',
                    constraints=dict(type='ineq',fun=lambda w:1-w.sum()),tol=1e-13)
    w=result.x
    g=-grad(w)
    if not result.success or w.sum()>1+1e-10 or max(0,g.max())-g@w>1e-6:
        raise ValueError(result)
    return w/4

def allocate(r,w,c):
    old=np.zeros(r.shape[1])
    v=1000.
    path=[]
    for x,target in zip(r,w,strict=True):
        p,cost=trade(old,v,target,c)
        old=p*(1+x)
        v+=cost+p@x
        path.append(v)
    path[-1]-=old.sum()*c
    return stats(path)

def compare(frame,c,bench=False):
    if not frame.index.equals(pd.date_range(frame.index[0],frame.index[-1],freq='W-SUN')) or frame.isna().any().any():
        raise ValueError('calendar')
    x=frame.values
    samples=[x[i-26:i] for i in range(26,len(x))]
    r=x[26:]
    if bench:
        scales=np.array([np.minimum(1,np.std(a[:,0])/np.std(a[:,1:],axis=0)) for a in samples])
        out={'TTF135':stats(1000*np.cumprod(1+r[:,0]))}
        for j,k in enumerate(frame.columns[1:]):
            y=r[:,j+1:j+2]
            out[k]=stats(1000*(1+y).prod(axis=1).cumprod()*(1-c)/(1+c))
            out[k+'_vol']=allocate(y,scales[:,j:j+1],c)
        return out
    w=np.array([kelly(a) for a in samples])
    equal=np.ones_like(w)/w.shape[1]
    out={k:allocate(r,z,c) for k,z in [('kelly',w),('equal25',equal*.25),
                ('matched',equal*w.sum(axis=1,keepdims=True)),('equal100',equal)]}
    out.update(weeks=len(w),first=str(frame.index[26].date()),last=str(frame.index[-1].date()),
               avg=dict(zip(frame.columns,w.mean(axis=0))))
    return out

if __name__=='__main__':
    prior=json.loads(Path('../ttf180/results.json').read_text())
    control=pd.read_csv('../ttf300/daily.csv',index_col=0,parse_dates=[0])
    report={}
    curves={}
    for label,alts in [('original','ETH SOL XRP ADA BNB'),('transfer','LTC LINK DOT ATOM BCH')]:
        op,cl=prices(['BTC']+alts.split())
        orders=schedule(cl)
        for bp,lag in [(7,0),(21,0),(21,1)]:
            key=f'{bp}bp_lag{lag}'
            nav=run(op,cl,orders,bp,lag)
            ref=prior[label][key]['base']
            a=stats(nav)
            if any(a[k]!=ref[k] for k in a):
                raise ValueError((label,key,a,ref['end']))
            report[label+'_'+key]=a
            if bp==7:
                np.testing.assert_allclose(nav,control[label+'_base'],atol=6e-8,rtol=0)
                annual=nav.groupby(nav.index.year).last()
                a['years']=dict(zip(map(str,annual.index),100*(annual.values/np.r_[1000,annual.values[:-1]]-1)))
                weekly=nav.resample('W-SUN').last().pct_change().dropna()
                a['without']= {str(n):round(nav.iloc[-1]/(1+weekly.nlargest(n)).prod(),2) for n in (1,3,5)}
            if label=='original' and lag==0:
                panel=pd.concat([nav.rename('TTF135'),cl[['BTC','ETH']]],axis=1).loc['2022':'2026-12-27']
                r=panel.resample('W-SUN').last().pct_change().iloc[1:]
                a['benchmark']=compare(r,bp/10000,True)
                a['single']=compare(r[['TTF135']],bp/10000)
                curves[str(bp)]=nav
    pd.DataFrame(curves).to_csv('nav.csv',index_label='day')
    Path('audit.json').write_text(json.dumps(report,indent=2)+'\n')

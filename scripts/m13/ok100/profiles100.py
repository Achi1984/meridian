"""Descriptive comparisons and frozen annual diagnostics. No order signals."""
import numpy as np
import pandas as pd
from decimal import Decimal
from statistics import median

COMMON=['volume','ratio','rv','forecast','btc']
def path(px):
    if len(px)!=7201 or not np.isfinite(px).all() or np.min(px)<=0: raise ValueError('path')
    first=Decimal(str(px[0]))
    lo=first*Decimal('.9')
    hi=first*Decimal('1.1')
    for p in px[1:]:
        x=Decimal(str(p))
        if x<=lo: return 'down'
        if x>=hi: return 'up' if Decimal(str(px[-1]))>=hi else 'reversal'
    return 'flat'

def panel(f,vols,raw,root):
    from independent100.reference import classify
    bn=pd.read_csv(root/'events2329.csv').query("age==7 and phase=='flat'").assign(venue='Binance')
    ok=pd.read_csv(root/'ok60/events.csv').query("reason=='proxy'").assign(venue='OKX')
    ok['coin']=ok.inst.str.replace('-USDT-SWAP','USDT',regex=False)
    keys=['venue','coin','day']
    prior=pd.concat([bn[keys+['btc','oi','depth']],ok[keys+['btc']]])
    a=f.merge(prior,on=keys,how='left',validate='one_to_one')
    rows=[]
    for r in a.itertuples():
        k=r.venue,r.coin,r.day
        px=raw[k][0][:7201]
        label=path(px)
        if label!=classify(px.tolist()): raise ValueError(k)
        vol=vols[k]
        v=median(vol[-5:])
        rows.append(dict(venue=r.venue,coin=r.coin,day=r.day,net=r.net,label=label,
                         volume=v,ratio=v/median(vol[:-5]),rv=r.rv,forecast=r.forecast,
                         btc=r.btc,oi=r.oi,depth=r.depth))
    result=pd.DataFrame(rows)
    if len(result)!=158 or not np.isfinite(result[COMMON]).all().all(): raise ValueError('coverage')
    return result

def auc(y,x):
    y=np.asarray(y,dtype=bool)
    x=np.asarray(x,float)
    if not np.isfinite(x).all(): raise ValueError('missing')
    if not y.any() or y.all(): return np.nan
    diff=x[y,None]-x[~y]
    return (np.sum(diff>0)+.5*np.sum(diff==0))/diff.size

def fit(train,test):
    def design(f):
        x=f[COMMON].to_numpy(dtype=float,copy=True)
        x[:,0]=np.log1p(x[:,0])
        return x
    x=design(train)
    center=x.mean(axis=0)
    sd=x.std(axis=0)
    sd[sd==0]=1
    x=(x-center)/sd
    y=train.y.to_numpy(dtype=float)
    beta=np.linalg.solve(x.T@x+np.eye(x.shape[1]),x.T@(y-y.mean()))
    return y.mean()+((design(test)-center)/sd)@beta

def split(f,year):
    t=pd.Timestamp(year,1,1)
    dates=pd.to_datetime(f.day)
    test=f[dates.dt.year==year]
    train=f[(dates+pd.Timedelta(days=5)<t)&~f.coin.isin(test.coin)]
    return train,test

def report(a,save):
    desc=[]; scores=[]; preds=[]
    for target,select,y in [('profit',a.net.notna(),a.net>0),
                            ('down',a.label!='flat',a.label=='down'),
                            ('up',a.label.isin(['up','reversal']),a.label=='up')]:
        f=a[select].copy()
        f['y']=y[select].astype(int)
        for period,g in [('all',f),('early',f[f.day<'2025']),('late',f[f.day>='2025'])]:
            for col in COMMON+['oi','depth']:
                b=g.dropna(subset=[col])
                pos=b.loc[b.y==1,col]; neg=b.loc[b.y==0,col]
                desc.append(dict(target=target,period=period,feature=col,n1=len(pos),n0=len(neg),
                     median1=pos.median(),median0=neg.median(),auc=auc(b.y,b[col])))
        annual=[]
        for year in [2024,2025,2026]:
            tr,te=split(f,year)
            valid=tr.y.nunique()==2 and len(te)>0
            x=fit(tr,te) if valid else np.full(len(te),np.nan)
            scores.append(dict(target=target,year=year,train=len(tr),train1=tr.y.sum(),n=len(te),
                 positive=te.y.sum(),rate=te.y.mean(),auc=auc(te.y,x) if valid else np.nan))
            if valid:
                annual.append(te[['venue','coin','day','y']].assign(target=target,score=x))
        if annual:
            p=pd.concat(annual)
            preds.append(p)
            scores.append(dict(target=target,year='pooled',n=len(p),positive=p.y.sum(),
                               rate=p.y.mean(),auc=auc(p.y,p.score)))
    save(desc,'profiles'); save(scores,'scores'); save(pd.concat(preds),'predictions')
    save(a.groupby('label').agg(n=('net','size'),wins=('net',lambda x:(x>0).sum()),
          net=('net','sum'),median=('net','median')).reset_index(),'paths')
    for i in [0,80]: save(a.iloc[i:i+80],f'panel{i}')

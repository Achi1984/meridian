"""One-minute stress envelope for the unchanged QT700 executions."""
from inputs720 import pd,collect,trades,keys
from replay680 import marks
import numpy as np

def load():
    a=trades()
    f=collect(keys(a))
    b=pd.read_csv('../btc291-300/phase.csv',parse_dates=['start','fund_at'])
    d=a.drop(columns='fast').merge(b,on=['symbol','side','start'],validate='one_to_one',how='left')
    if d.aligned.isna().any():
        raise ValueError('missing phase')
    return d,f

def envelope(r,f,k):
    ix=pd.date_range(r.start,periods=121,freq='min')
    names={f'{r.symbol}USDT-1m-{t:%Y-%m}.zip' for t in (ix[0],ix[-1])}
    a=pd.concat([marks(f[name]) for name in sorted(names)]).loc[ix]
    hi,lo=a.high.to_numpy()/r.price,a.low.to_numpy()/r.price
    best,worst=(hi,lo) if r.side==1 else (lo,hi)
    cost=k*(7 if r.fast else 2)/10000+r.side*r.paid/r.price*(ix>=r.fund_at)
    adverse=r.side*(worst-1)-cost
    required=max(.005*worst-adverse)
    if k==1 and pd.notna(r.required) and abs(required-r.required)>1e-9:
        raise ValueError('QT680 margin')
    path=r.entry*np.column_stack([r.side*(best-1)-cost,adverse]).ravel()
    return np.append(path,r.net if k==1 else r.stress),required

def summary(g):
    days=g.groupby(g.start.dt.date).stress.sum()
    return dict(n=len(g),net=g.net.sum(),stress=days.sum(),
                ex3=days.sum()-days.clip(lower=0).nlargest(3).sum())

def stats(d):
    rows=[]
    for s,g in d.groupby('symbol'):
        h=g[g.start.dt.year<2026]
        for label,z in [('history',h),('discovery',g[g.start.dt.year==2026])]:
            for phase,a in [('all',z),('with',z[z.aligned]),('against',z[~z.aligned])]:
                rows.append(dict(symbol=s,period=label,phase=phase,**summary(a)))
        for y in range(2022,2026):
            rows.append(dict(symbol=s,period=f'omit{y}',phase='all',**summary(h[h.start.dt.year!=y])))
    pd.DataFrame(rows).to_csv('phases.csv',index=False,float_format='%.12g')

def drawdown(values,ref=None):
    v=np.asarray(values)
    if not np.isfinite(v).all() or v.min()<=0:
        raise ValueError('balance')
    result=max(1-v/np.maximum.accumulate(v))
    if ref and abs(ref(v.tolist())-result)>1e-10:
        raise ValueError('drawdown')
    return result*100

def evaluate(paths,sizes,ref=None):
    pnl=paths[:,-1]*sizes
    start=1000+np.r_[0,np.cumsum(pnl)[:-1]]
    v=(start[:,None]+paths*sizes[:,None]).ravel()
    return dict(net=pnl.sum(),sd=pnl.std(ddof=1) if len(pnl)>1 else None,closed=drawdown(np.r_[1000,1000+pnl.cumsum()],ref),
                intraday=drawdown(np.r_[1000,v],ref))

def run(ref=None):
    d,f=load()
    stats(d)
    prior=pd.read_csv('../qt681-700/curve.csv',parse_dates=['start'])
    risk=[]
    leverage=[]
    collateral=[]
    for k,col in [(1,'net'),(2,'stress')]:
        curve=prior[prior.cost==col].reset_index(drop=True)
        if not curve.start.equals(d.start) or not np.allclose(curve.pnl,d[col]/2000):
            raise ValueError('calendar')
        p,req=map(np.asarray,zip(*(envelope(r,f,k) for r in d.itertuples())))
        for t,m,a in zip(d.start,req,p):
            if k==1:
                risk.append(dict(start=t,required=m,worst=min(a),best=max(a)))
        for label,mask in [('history',d.start.dt.year<2026),('combined',d.start.notna())]:
            for lev in [3,5,10]:
                for group,idx in [('all',mask),('sized',mask&(curve.history>=30))]:
                    buffer=1/lev-req[idx]
                    worst=d.loc[idx].iloc[buffer.argmin()]
                    collateral.append(dict(period=label,cost=col,group=group,lev=lev,n=len(buffer),
                        breaches=sum(buffer<=0),margin_per_1000=1000/lev,
                        min_buffer_per_1000=1000*min(buffer),symbol=worst.symbol,start=worst.start))
            ix=mask&(curve.history>=30)
            x=p[ix]
            weights={}
            for policy,w in [('kelly',curve.weight),('matched',pd.Series(.25,index=d.index))]:
                before=curve[policy].shift(fill_value=1000).clip(upper=1000)
                sizes=(before*w/2000)[ix].to_numpy()
                if not np.allclose(1000+np.cumsum(x[:,-1]*sizes),curve.loc[ix,policy],atol=1e-7,rtol=0):
                    raise ValueError('capital drift')
                weights[policy]=sizes
            base=x[:,-1]
            weights['equal_sd']=np.full(len(x),np.std(base*weights['kelly'])/np.std(base))
            for policy,size in weights.items():
                for lev in [1,3,5,10]:
                    hits=int(((req[ix]>=1/lev)&(size>0)).sum())
                    result={} if hits else evaluate(x,size*lev,ref)
                    leverage.append(dict(period=label,cost=col,policy=policy,lev=lev,n=len(x),
                        breaches=hits,avg_nominal=(d.entry[ix]*size*lev).mean(),**result))
    d[['symbol','start','side','entry','net','aligned']].merge(pd.DataFrame(risk),on='start',validate='one_to_one').to_csv('risk.csv',index=False,float_format='%.12g')
    pd.DataFrame(collateral).to_csv('collateral.csv',index=False,float_format='%.12g')
    pd.DataFrame(leverage).to_csv('results.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()

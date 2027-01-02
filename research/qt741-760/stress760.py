from pathlib import Path
import sys
sys.path.insert(0,str(Path('../qt721-740').resolve()))
from replay740 import data,archives,trades,pd,collect,extract,execute,budget,minute,path,np,drawdown
from itertools import groupby

def risk(pnl):
    values=np.asarray(pnl)
    streak=max((len(list(g)) for loss,g in groupby(values<0) if loss),default=0)
    return streak,drawdown(np.r_[1000.,1000+values.cumsum()])/100

def bootstrap(pnl):
    n=len(pnl)
    if n<5:
        raise ValueError('history')
    starts=np.random.default_rng(741).integers(n,size=(10000,(n+4)//5))
    ids=((starts[:,:,None]+np.arange(5))%n).reshape(10000,-1)[:,:n]
    samples=np.asarray(pnl)[ids]
    nav=1000+samples.cumsum(axis=1)
    peak=np.maximum.accumulate(np.maximum(nav,1000),axis=1)
    dd=(1-nav/peak).max(axis=1)
    count=longest=np.zeros(10000,dtype=int)
    for x in samples.T:
        count=np.where(x<0,count+1,0)
        longest=np.maximum(longest,count)
    return dict(p05=np.quantile(nav[:,-1]-1000,.05),below=np.mean(nav[:,-1]<1000),
                dd95=100*np.quantile(dd,.95),series95=np.quantile(longest,.95,method='higher'))

def size(mode,kelly,vol):
    return {'cap':min(kelly,vol),'kelly':kelly,'vol':vol}[mode]

def run(ref=None):
    d=data().merge(pd.read_csv('../btc311-320/groups.csv',parse_dates=['start']),on=['symbol','start'],validate='one_to_one')
    files=collect(archives(d))
    raw=pd.read_csv('windows.csv.gz',parse_dates=['slot'],float_precision='round_trip')
    tape=dict(tuple(raw.groupby(['symbol','slot'],sort=False)))
    orig=trades().set_index('start')
    curve=pd.read_csv('../qt681-700/curve.csv',parse_dates=['start']).set_index(['cost','start'])
    market={}
    for r in d.itertuples():
        t=r.start
        if t not in orig.index:
            continue
        if curve.loc[('net',t),'history']<30:
            continue
        market[t]=(r,tape[r.symbol,t],tape[r.symbol,t+pd.Timedelta('120min')],minute(r,files))
    if len(market)!=83:
        raise ValueError('calendar')
    records=[]
    totals=[]
    for cost,k in [('net',1),('stress',2)]:
        for mode in ['kelly','vol','cap']:
            for delay in [1,5,15]:
                nav=peak=1000.
                for t,(r,a,b,window) in market.items():
                    w=size(mode,curve.loc[(cost,t),'weight'],budget(r.sigma))
                    target=min(nav,1000)*w*1.5
                    v,p,g,f=execute(r,target,a[a.ms>=t.value//10**6+delay*1000],b)
                    pnl=g-k*f
                    dd=0.
                    if v:
                        x,required=path(r,window,v,p,pnl,k)
                        if required>=1/3:
                            raise ValueError('margin')
                        dd=drawdown(np.r_[peak,nav+x])
                        peak=max(peak,nav+x.max())
                    nav+=pnl
                    records.append(dict(cost=cost,mode=mode,delay=delay,start=t,symbol=r.symbol,
                        target=target,filled=v,pnl=pnl,nav=nav,dd=dd))
    frame=pd.DataFrame(records)
    for (cost,mode,delay),g in frame.groupby(['cost','mode','delay']):
        for label,h in [('history',g[g.start.dt.year<2026]),('discovery',g[g.start.dt.year==2026])]:
            filled=h[h.filled>0]
            vals=filled.pnl.tolist()
            loss,close=risk(vals)
            if ref:
                s,x=ref(vals)
                if s!=loss or abs(x-close)>1e-10:
                    raise ValueError('reference')
            totals.append(dict(cost=cost,mode=mode,delay=delay,period=label,n=len(h),fills=len(vals),
                partial=sum(filled.filled<filled.target-1e-7),net=sum(vals),loss_run=loss,
                dd_close=close*100,dd_open=h.dd.max() if label=='history' else None,
                **(bootstrap(vals) if label=='history' else {})))
    z=pd.DataFrame(totals)
    base=pd.read_csv('../qt721-740/results.csv').query("lev==3 and period!='combined' and policy!='fixed'")
    for r in base.itertuples():
        x=z[(z['mode']==r.policy)&(z.cost==r.cost)&(z.delay==1)&(z.period==r.period)]
        if abs(x.net.item()-r.net)>1e-6:
            raise ValueError('QT740')
    z.to_csv('results.csv',index=False,float_format='%.11g')
    for cost,g in frame.groupby('cost'):
        g.to_csv(cost+'.csv',index=False,float_format='%.11g')

if __name__=='__main__':
    extract()
    run()

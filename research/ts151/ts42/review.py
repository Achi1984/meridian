"""TS42-50, retrospective selection diagnostics on fixed TS41 only."""
from pathlib import Path
from itertools import combinations
import hashlib,json
from statistics import NormalDist
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'ts41'
PINS={'weeks':'0f63e9bc0bd2878b089d6d9cdffcdcfbed1afbb0c21313c6391060f7154f4a5f',
      'ledger':'ff4ce8d34aedcc55008143188956bfbeb69472c0fa3b1614076782c5558de1f1'}
MODELS=['residual','raw']
def read(name):
    p=BASE/(name+'.csv')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError('input changed')
    return pd.read_csv(p,parse_dates=['entry'],float_precision='round_trip')

def sr(x):
    x=np.asarray(x)
    if len(x)<2 or not np.isfinite(x).all() or x.std(ddof=1)==0:
        raise ValueError('undefined Sharpe')
    return float(x.mean()/x.std(ddof=1))

def dsr(x,spread,n):
    if n<2 or spread<=0:raise ValueError('invalid trial assumptions')
    z=NormalDist()
    gamma=np.euler_gamma
    target=spread*((1-gamma)*z.inv_cdf(1-1/n)+gamma*z.inv_cdf(1-1/(n*np.e)))
    s=sr(x)
    u=(x-np.mean(x))/np.std(x)
    var=1-np.mean(u**3)*s+(np.mean(u**4)-1)*s*s/4
    if var<=0:raise ValueError('invalid variance')
    return z.cdf(float((s-target)*np.sqrt((len(x)-1)/var)))

def stability(x):
    blocks=np.array_split(np.arange(len(x)),8)
    rows=[]
    for group in combinations(range(8),4):
        train=np.concatenate([blocks[i] for i in group])
        test=np.setdiff1d(np.arange(len(x)),train)
        a,b=[sr(x.residual.iloc[j])-sr(x.raw.iloc[j]) for j in (train,test)]
        if min(abs(a),abs(b))<1e-12:raise ValueError('tie')
        rows.append(dict(train='-'.join(str(i+1) for i in group),train_delta=a,
                         test_delta=b,flip=bool(a*b<0)))
    return pd.DataFrame(rows)

def direction_test(ledger,x):
    g=ledger[ledger.model=='residual'].sort_values('entry',kind='stable')
    if not g.groupby('entry').size().eq(4).all() or not g.entry.drop_duplicates().reset_index(drop=True).equals(pd.Series(x.index)):
        raise ValueError('unpaired slots')
    def matrix(v):return np.asarray(v).reshape(-1,4)
    ratio=(g.low+g.high)/(2*g.open)
    move=matrix((ratio-1-g.cash/g.open)*g.weight.abs())
    cost=matrix(.0011*(1+ratio)*g.weight.abs()).sum(axis=1)
    np.testing.assert_allclose((move*np.sign(matrix(g.weight))).sum(axis=1)-cost,x.residual,atol=1e-12)
    masks=np.full((6,4),-1)
    for i,cols in enumerate(combinations(range(4),2)):masks[i,list(cols)]=1
    pay=move@masks.T-cost[:,None]
    draws=np.random.Generator(np.random.PCG64(3243)).integers(6,size=(10000,len(x)))
    r=pay[np.arange(len(x)),draws]
    if np.min(r)<=-1:raise ValueError('insolvency')
    nav=1000*np.prod(1+r,axis=1)
    observed=1000*np.prod(1+x.residual)
    hits=int((nav>=observed-1e-9).sum())
    return dict(draws=len(nav),at_least_observed=hits,tail_plus_one=(1+hits)/10001,
                losses=int((nav<1000).sum()),p05=np.quantile(nav,.05),median=np.median(nav),
                p95=np.quantile(nav,.95))

def forward(frame,asof):
    # Require both accounts, even for an idle week. Never splice development returns.
    asof=pd.Timestamp(asof)
    if asof.tzinfo is None:raise ValueError('UTC cutoff required')
    idx=pd.date_range(pd.Timestamp('2027-01-05',tz='UTC'),asof.tz_convert('UTC')-pd.Timedelta(days=7),freq='7D')
    if (not frame.index.equals(idx) or list(frame.columns)!=MODELS or
        not np.isfinite(frame.values).all() or (frame.values<=-1).any()):
        raise ValueError('missing, future or invalid observation')
    return 1000*(1+frame).cumprod()

def run():
    weeks=read('weeks')
    x=weeks.pivot(index='entry',columns='model',values='net')[MODELS]
    if not x.index.equals(pd.date_range('2024-01-02',periods=53,freq='7D',tz='UTC')):
        raise ValueError('unexpected calendar')
    spread=x.apply(sr).std(ddof=1)
    stats=[]
    for model in MODELS:
        v=x[model]
        nav=np.r_[1000,1000*np.cumprod(1+v)]
        stats.append(dict(model=model,weekly_sharpe=sr(v),end=nav[-1],
            drawdown=min(nav/np.maximum.accumulate(nav)-1),
            ex_best5=1000*np.prod(1+v.drop(v.nlargest(5).index)),
            stress=1000*np.prod(1+weeks.loc[weeks.model==model,'stress']),
            wins=int((v>0).sum()),forward_weeks=0,released=False,
            **{'dsr_'+str(n):dsr(v,spread,n) for n in (2,10,100,1000)}))
    table=pd.DataFrame(stats).sort_values('weekly_sharpe',ascending=False)
    table.to_csv(HERE/'ranking.csv',index=False)
    split=stability(x)
    split.to_csv(HERE/'splits.csv',index=False)
    quarters=pd.DataFrame([dict(first=b.index[0],last=b.index[-1],weeks=len(b),
        **{m:sr(b[m]) for m in MODELS}) for b in (x.iloc[i] for i in np.array_split(np.arange(len(x)),4))])
    quarters.to_csv(HERE/'segments.csv',index=False)
    report=dict(random=direction_test(read('ledger'),x),rank_flips=int(split.flip.sum()),
                splits=len(split),spread=spread,global_pbo=None,global_dsr=None)
    (HERE/'diagnostics.json').write_text(json.dumps(report,indent=2)+'\n')
    print(table.to_string(index=False),quarters.to_string(index=False),report,sep='\n')
if __name__=='__main__':run()

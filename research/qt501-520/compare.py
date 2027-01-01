"""Frozen diagnostics #3680. A missing observation never stands for zero."""
import numpy as np
from metrics import pd,keys,key,Path
from sources import collect

def oi_change(series,sym,t):
    a=series.get((sym,t-pd.Timedelta('20min')))
    b=series.get((sym,t-pd.Timedelta('5min')))
    return b/a-1 if a and b and min(a,b)>0 else np.nan

def control(day,pb,losses):
    return min((ts for ts,val in losses if ts[:10]!=day),
               key=lambda ts:(abs(dict(losses)[ts]-pb),ts),default=None)

def prepare():
    d=pd.read_csv('../btc191-200/panel.csv',parse_dates=['start'])
    x=pd.read_csv('../qt481-500/partials.csv',parse_dates=['start'])
    d=d.merge(x[['start','cost','partial']],how='left',on=['start','cost'],validate='many_to_one')
    d['pnl']=d.maker.where(d.symbol!='ALGO',d.partial)
    if d.pnl.isna().any() or d.duplicated(['symbol','cost','start']).any():
        raise ValueError('input or coverage')
    files=collect(keys(d))
    obs={}
    for name,p in files.items():
        if not p:
            continue
        sym=name.split('USDT-')[0]
        a=pd.read_csv(p,parse_dates=['create_time'])
        if not a.symbol.eq(sym+'USDT').all():
            raise ValueError(name)
        for t,v in zip(a.create_time,a.sum_open_interest):
            if (sym,t) in obs and obs[sym,t]!=v:
                obs[sym,t]=np.nan
            else:
                obs[sym,t]=v
    d['oi']=[oi_change(obs,r.symbol,r.start-pd.Timedelta('1min')) for r in d.itertuples()]
    d['year']=d.start.dt.year
    return d

def analyze(d,ref=None):
    results=[]
    pairs=[]
    for (s,y,k),g in d.groupby(['symbol','year','cost']):
        flags={'volume':g.vol.ge(5),'oi':g.oi.lt(0).where(g.oi.notna()),
              'funding':g.change.lt(0).where(g.change.notna()),
              'squeeze':((g.oi<0)&(g.hour>0)).where(g.oi.notna())}
        for name,flag in flags.items():
            for value,mask in [('yes',flag.eq(True)),('no',flag.eq(False)),('missing',flag.isna())]:
                z=g[mask]
                results.append(dict(symbol=s,year=y,cost=k,feature=name,value=value,n=len(z),
                    filled=(z.pnl!=0).sum(),wins=(z.pnl>0).sum(),big=(z.pnl>=50).sum(),
                    net=z.pnl.sum(),ex3=z.pnl.sum()-z.pnl.clip(lower=0).nlargest(3).sum()))
        if k!=1:
            continue
        losses=[(str(r.start),r.pullback) for r in g[g.pnl<0].itertuples()]
        for r in g[g.pnl>=50].itertuples():
            args=(str(r.start.date()),r.pullback,losses)
            ts=control(*args)
            if ref and ref(*args)!=ts:
                raise ValueError('control mismatch')
            m=g[g.start==pd.Timestamp(ts)].iloc[0] if ts else None
            row=dict(symbol=s,year=y,winner=r.start,loss=ts)
            for col in ['pnl','pullback','vol','hour','oi','funding','change']:
                row['win_'+col]=getattr(r,col)
                row['loss_'+col]=m[col] if ts else np.nan
            pairs.append(row)
    return pd.DataFrame(results),pd.DataFrame(pairs)

def run(ref=None):
    d=prepare()
    z,p=analyze(d,ref)
    if not ref:
        z.to_csv('groups.csv',index=False,float_format='%.10g')
        p.to_csv('pairs.csv',index=False,float_format='%.10g')
        d[d.cost==1][['symbol','start','oi','pnl']].to_csv('observations.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()

"""M22.121–150. Common UTC exit weeks, 1000 USDT. No new signals."""
from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
import pandas as pd
import risk51

PIN='3231441a9b33d4c0422fcdc28e96679cfa94f9ae91f4a6e973c27c2a49f6b17d'


def downside(a,b):
    if not len(a) or len(a)!=len(b) or not np.isfinite([a,b]).all():
        raise ValueError('unpaired')
    a,b=np.asarray(a),np.asarray(b)
    loss=a<0
    worst=np.argsort(a,kind='stable')[:min(5,int(loss.sum()))]
    return (loss.sum(),(loss&(b<0)).sum(),b[loss].sum(),b[worst].sum())


def block(diff):
    n=len(diff)
    starts=np.random.default_rng(22101).integers(n,size=(10000,(n+3)//4))
    ids=((starts[:,:,None]+np.arange(4))%n).reshape(10000,-1)[:,:n]
    return np.percentile(np.asarray(diff)[ids].mean(axis=1),[2.5,97.5])


def stress(x):
    return sum(x)-sum(sorted(v for v in x if v>0)[-5:])


def weeks(ts,net,start,end):
    dates=pd.to_datetime(ts,unit='ms',utc=True).dt.tz_localize(None)
    if not len(ts) or min(ts)<start or max(ts)>=end or not np.isfinite(net).all():
        raise ValueError('data outside archive')
    grid=pd.period_range(pd.Timestamp(start,unit='ms'),pd.Timestamp(end-1,unit='ms'),freq='W-SUN')
    return net.groupby(dates.dt.to_period('W-SUN')).sum().reindex(grid,fill_value=0.).to_numpy()


def run(out,ref=None):
    raw=out/'carrytrades220.csv'
    if sha256(raw.read_bytes()).hexdigest()!=PIN:
        raise ValueError('carry drift')
    trades=pd.read_csv(raw)
    flows=pd.read_csv(out/'flows.csv')
    rows,details,carry=[],[],[]
    for era,(start,end) in risk51.WINDOWS.items():
        window={'early':'2022-23','OKX':'2024-26'}[era]
        for bp in (7,14):
            key=dict(era=era,bp=bp)
            legs={}
            annual={}
            for name in ['core','short']:
                d=flows[(flows.era==era)&(flows.bp==bp)&(flows.book==name)]
                legs[name]=weeks(d.exit,d.net,start,end)
                annual[name]=d.net[pd.to_datetime(d.exit,unit='ms').dt.year==2022].sum()
            g=trades[(trades.era==window)&(trades.bp==bp)]
            for (sym,rule),d in g.groupby(['symbol','rule']):
                np.testing.assert_allclose(d.basis+d.residual+d.funding-d.fees,d.net,rtol=0,atol=1e-8)
                w=weeks(d.exit_ms,d.net,start,end)
                carry.append(dict(**key,symbol=sym,rule=rule,n=len(d),basis=d.basis.sum(),
                    residual=d.residual.sum(),funding=d.funding.sum(),fees=d.fees.sum(),
                    net=w.sum(),ex5=stress(w)))
                if rule=='positive':
                    legs[sym]=w
                    annual[sym]=d.net[pd.to_datetime(d.exit_ms,unit='ms').dt.year==2022].sum()
            def mix(v):
                c=.8*v['core']
                h=v['short']
                f=.1*(v['BTC']+v['ETH'])
                return dict(defensive=v['core'],cash=c,short=c+h,carry=c+f,split=c+.5*(h+f))
            paths=mix(legs)
            years=mix(annual)
            base=paths['cash']
            for name,x in paths.items():
                addon=x-base
                neg,both,loss_sum,worst=downside(base,addon)
                if ref:
                    np.testing.assert_allclose(ref(base.tolist(),addon.tolist()),
                        [neg,both,loss_sum,worst],rtol=0,atol=1e-8)
                lo,hi=block(addon)
                nav=np.r_[1000.,1000.+np.cumsum(x)]
                if min(nav)<=0:
                    raise ValueError('insolvent')
                rows.append(dict(**key,model=name,n=len(x),net=x.sum(),ex5=stress(x),
                    weekly_dd_pct=100*max(1-nav/np.maximum.accumulate(nav)),
                    net_2022=years[name] if era=='early' else None,
                    addon=addon.sum(),low=lo,high=hi,weak=neg,both_loss=both,
                    helped=((base<0)&(addon>0)).sum(),rescued=((base<0)&(x>=0)).sum(),
                    addon_weak=loss_sum,addon_worst5=worst,
                    passed=lo>0 and addon.sum()>0 and stress(x)>0))
            grid=pd.period_range(pd.Timestamp(start,unit='ms'),pd.Timestamp(end-1,unit='ms'),freq='W-SUN')
            details.extend(dict(**key,week=str(t),**{k:v[i] for k,v in paths.items()}) for i,t in enumerate(grid))
    for label,table in [('portfolios',rows),('weekly',details),('funding',carry)]:
        pd.DataFrame(table).to_csv(out/(label+'.csv'),index=False,float_format='%.9f')


if __name__=='__main__':
    run(Path(sys.argv[1]))

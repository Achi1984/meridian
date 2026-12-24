"""M13.86 descriptive decomposition of frozen full-size proxy trades, #2396."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
KEY=['venue','coin','day']

def join(a,b):
    f=a.merge(b,on=KEY,how='left',validate='one_to_one',indicator=True)
    if not f._merge.eq('both').all(): raise ValueError(f.loc[f._merge!='both',KEY])
    return f.drop(columns='_merge')

def trades():
    f=pd.concat(pd.read_csv(ROOT/f'ok85/ledger{i}.csv') for i in range(7))
    f=f.query("bp==10 and share==1 and status=='proxy'").copy()
    if not f.day.between('2021-12-01','2026-11-25').all() or len(f)!=170:
        raise ValueError('scope')
    stops=pd.concat(pd.read_csv(p) for p in sorted((ROOT/'ok75').glob('*_10_*.csv')))
    f=join(f,stops.query("mode=='instant'")[KEY+['stop','last']])
    prior=pd.read_csv(ROOT/'ok70/prior.csv')
    f=join(f,prior[KEY+['median','valid']])
    if not (f.valid.eq(1)&f['median'].gt(0)).all(): raise ValueError('invalid volume')
    bn=pd.read_csv(ROOT/'events2329.csv').query("age==7 and phase=='flat'").assign(venue='Binance')
    ok=pd.read_csv(ROOT/'ok60/events.csv').query("reason=='proxy'").assign(venue='OKX')
    ok['coin']=ok.inst.str.replace('-USDT-SWAP','USDT',regex=False)
    f=join(f,pd.concat([bn[KEY+['btc','oi','depth','volM']],ok[KEY+['btc']]],ignore_index=True))
    if not ((f.btc<0)==f.negative).all() or not f.btc.abs().le(5).all():
        raise ValueError('BTC phase')
    f['period']=np.where(f.day<'2026-01-01','prior','2026')
    f['gross']=f.net+f.fees-f.funding
    if not np.allclose((2*f.amount-f.gross)*.001,f.fees):
        raise ValueError('fees')
    f['equal50']=f.net*50/f.amount
    # Same aggregate entry notional per venue/period, no changes to exit fractions.
    f['matched']=f.equal50*f.groupby(['venue','period']).amount.transform('mean')/50
    f['result']=np.where(f.net<0,'loss','nonloss')
    return f

def stats(g):
    low=g.loc[g.net.idxmin()]
    return dict(n=len(g),wins=sum(g.net>0),stops=sum(g.stop),gross=g.gross.sum(),
                fees=g.fees.sum(),funding=g.funding.sum(),net=g.net.sum(),
                mean=g.net.mean(),equal50=g.equal50.sum(),size_delta=g.net.sum()-g.equal50.sum(),
                amount=g.amount.sum(),matched=g.matched.sum(),
                worst=low.coin,worst_net=low.net,without_worst=g.net.sum()-low.net,
                median_prior_turnover=g['median'].median(),median_volM=g.volM.dropna().median(),
                n_oi=g.oi.count(),median_oi_pct=g.oi.dropna().median(),
                n_depth=g.depth.count(),median_depth=g.depth.dropna().median())

def main():
    f=trades()
    rows=[]
    for (v,p),a in f.groupby(['venue','period']):
        for col in ['all','stop','negative','result']:
            groups=[('all',a)] if col=='all' else a.groupby(col)
            for label,g in groups:
                rows.append(dict(venue=v,period=p,group=col,label=label,**stats(g)))
    df=pd.DataFrame(rows)
    df.to_csv(HERE/'loss_groups.csv',index=False,float_format='%.10g')
    f[f.period=='2026'][KEY+['btc','stop','last','amount','gross','fees','funding','net','equal50',
                            'matched','median','volM','oi','depth']].to_csv(HERE/'loss_2026.csv',index=False,float_format='%.10g')

if __name__=='__main__': main()

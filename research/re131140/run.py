"""Reproduce the fixed plan in #2884."""
from pathlib import Path
import numpy as np
import pandas as pd
import engine as e

CONTROLS = ['RE81','hold','RE102','RE103','RE121','RE124','RE126','RE127']
MODELS = CONTROLS+['RE131','RE133','RE134','RE135']
SAVERS = ['RE126','RE103','RE81','hold']
KEY = 'era model cost lag'
FIELDS = 'net cagr dd calmar vol no5 fees orders transferred'


def crisis(eq,start,end):
    prior = eq.loc[eq.index<pd.Timestamp(start)]
    initial = prior.iloc[-1] if len(prior) else 1000.
    v = np.r_[initial,eq.loc[start:end]]
    if len(v)<2:
        raise ValueError('empty period')
    return 100*(v[-1]/initial-1),100*(1-v/np.maximum.accumulate(v)).max()


def run(out=Path('.'),audit=None):
    if e.old.r.END!='2026-11-30' or any(end>e.old.r.END for _,end in e.s.ERAS.values()):
        raise ValueError('locked')
    for name in "ACWI.json DBC.json USMV.json QUAL.json btc.csv coinbase.csv fx.csv prices.parquet rates.csv yahoo.json".split():
        if not Path(name).is_file():
            raise FileNotFoundError(name)
    c,o,rate,btc,b,_ = e.old.prev.inputs()
    if max(c.index.max(),btc.index.max())>pd.Timestamp(e.old.r.END):
        raise ValueError('input beyond cutoff')
    rng = np.random.default_rng(111120)
    scores,saving,windows,stress,events,decisions = [],[],[],[],[],[]
    for era,(start,end) in e.s.ERAS.items():
        dates = c.loc[start:end].index
        data = e.old.inputs(c,o,rate,btc,b,dates)
        ix = e.old.prev.blocks(len(dates),rng)
        for t,row in data[-1].items():
            decisions.append((era,dates[t].date(),*row,*[e.instructions(m,row)[0] for m in MODELS]))
        for cost in ('base','stress'):
            for lag in (1,2):
                for m in MODELS:
                    key = (era,m,cost,lag)
                    eq,last,fees,n,_,moved,log,_,_ = e.simulate(data,m,cost,lag)
                    scores.append((*key,*e.p.metric(eq),fees,n,moved))
                    events.extend((*key,*event) for event in log)
                    if era=='late':
                        for a,z in [('2020-01-01','2020-03-31'),('2022-01-01','2022-12-31')]:
                            windows.append((*key,a,z,*crisis(eq,a,z)))
                    if cost=='base' and lag==1:
                        stress.append((era,m,*e.old.prev.stress(eq,ix)))
                for m in SAVERS:
                    eq,last,fees,n,_,_,_,dep,raw = e.simulate(data,m,cost,lag,True)
                    paid = 1000+dep.sum()
                    result = e.p.metric(eq)
                    saving.append((era,m,cost,lag,paid,last,last-paid,*result[1:3],fees,n))
                    if audit:
                        audit(last-paid,eq,result[2],dep,raw)
    df = pd.DataFrame(scores,columns=(KEY+' '+FIELDS).split())
    df['passes'] = (df.cagr>=12)&(df.dd<15)&(df.no5>0)
    rank = df.groupby('model').agg(min_calmar=('calmar','min'),min_cagr=('cagr','min'),
        max_dd=('dd','max'),min_no5=('no5','min'),passes=('passes','sum'),cases=('net','size')).reset_index()
    prior = pd.read_csv('../re121130/combined.csv')
    combined = pd.concat([prior[~prior.model.isin(MODELS)],rank]).sort_values('min_calmar',ascending=False)
    ref = pd.read_csv('../re121130/scores.csv').set_index(KEY.split())
    actual = df[df.model.isin(CONTROLS)].set_index(KEY.split())[FIELDS.split()]
    changes = actual-ref.loc[actual.index,actual.columns]
    delta = changes.loc[changes.abs().max(axis=1)>1e-5].reset_index()
    tables = dict(scores=df,combined=combined,changes=delta,
        savings=pd.DataFrame(saving,columns=(KEY+' paid final profit tw_cagr tw_dd fees orders').split()),
        crisis=pd.DataFrame(windows,columns=(KEY+' start end return_pct dd').split()),
        events=pd.DataFrame(events,columns=(KEY+' date action usd').split()),
        targets=pd.DataFrame(decisions,columns='era first_open risk breadth trend btc125 corr63 corr252'.split()+MODELS),
        bootstrap=pd.DataFrame(stress,columns='era model p05_return median_return p95_dd pct_loss pct_dd_ge15'.split()))
    if (len(combined)!=45 or not combined.model.is_unique or not combined.cases.eq(8).all()
        or len(actual)!=64 or len(saving)!=32 or len(windows)!=96 or df.duplicated(KEY.split()).any()):
        raise ValueError('coverage')
    for name,tab in tables.items():
        if tab.isna().any().any():
            raise ValueError(name)
        tab.to_csv(out/(name+'.csv'),index=False,float_format='%.7f')


if __name__=='__main__':
    run()

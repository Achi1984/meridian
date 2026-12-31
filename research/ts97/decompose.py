"""TS97–98 · Four predefined counterfactuals, no strategy selection."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'ts71'))
from study import checked,risk

KEY=['era','cost','lag']
MODELS=['E0B0','E0B1','E1B0','E1B1']
METRICS=['cagr','volatility','drawdown','end_usd']

def effects(a,b,c,d):
    # a=fixed and cash, b=BTC only, c=dynamic ETF only, d=full
    return dict(full_minus_fixed=d-a,etf_without_btc=c-a,btc_without_etf=b-a,
                etf_with_btc=d-b,btc_with_etf=d-c,interaction=d-b-c+a,
                etf_average=((c-a)+(d-b))/2,btc_average=((b-a)+(d-c))/2)

def run():
    data=checked('../ts97/paths.csv.gz','48efdcabde3955c11549bc176ca15e0c00d87945f0da2766b183ef43549434a2')
    ref=checked('../ts61/daily.csv.gz','3cc00f4d7f91889ce8a65261dc6027529b580a7f006ff8e629cb59de45efcfe5')
    pd.testing.assert_frame_equal(data[KEY+['date']],ref[KEY+['date']])
    np.testing.assert_array_equal(data.E1B1,ref.RE134)
    data.index=pd.to_datetime(data.date)
    cases=[]
    deltas=[]
    for group,frame in data.groupby(KEY,sort=False):
        meta=dict(zip(KEY,group))
        stats={}
        for name in MODELS:
            stats[name],_=risk(frame[name],.001 if meta['cost']=='base' else .002)
            cases.append(dict(**meta,model=name,**stats[name]))
        for metric in METRICS:
            delta=effects(*(stats[m][metric] for m in MODELS))
            deltas.append(dict(**meta,metric=metric,**delta))
    return pd.DataFrame(cases),pd.DataFrame(deltas)

if __name__=='__main__':
    cases,deltas=run()
    cases.to_csv(ROOT/'cases.csv',index=False,float_format='%.8f')
    deltas.to_csv(ROOT/'effects.csv',index=False,float_format='%.8f')

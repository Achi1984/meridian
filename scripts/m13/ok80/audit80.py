"""Quantity audit. Observed grids are diagnostics, not exchange filters."""
import numpy as np
import pandas as pd
from sim80 import ROOT

def audit():
    grids=pd.concat([pd.read_csv(f'grid{i}.csv') for i in range(4)],ignore_index=True)
    b=pd.read_csv('legs.tmp').query('bp==10')
    a=pd.read_csv('trades.tmp').query('bp==10')
    bn=b[b.venue=='Binance'].merge(grids[['coin','day','step']].rename(columns={'step':'empirical'}),
        on=['coin','day'],how='left',validate='many_to_one')
    if not (grids.step.dropna()>0).all(): raise ValueError('grid')
    bn['off']=(bn.units/bn.empirical-(bn.units/bn.empirical).round()).abs()>1e-7
    depth=pd.read_csv(ROOT/'ok75/bands.csv')
    bn=bn.merge(depth,on=['coin','day','minute'],how='left',validate='many_to_one')
    bn['exceeds']=bn.paid>bn.ask1
    bn.groupby('mode').agg(legs=('units','size'),estimated=('empirical','count'),off=('off','sum'),
        depth=('ask1','count'),exceeds=('exceeds','sum')).to_csv('binance_audit.csv')
    for v in ['OKX','Binance']:
        x=a[(a.venue==v)&(a['mode']=='bundle')][['coin','day','amount','entry_cut','net']]
        y=b[(b.venue==v)&(b['mode']=='bundle')].groupby(['coin','day']).agg(legs=('paid','size'),
            tiny=('small','sum'),smallest=('paid','min')).reset_index()
        detail=x.merge(y,on=['coin','day'],validate='one_to_one')
        detail.to_csv(v+'_audit.csv',index=False,float_format='%.10f')
    print(b[(b['mode']=='bundle')&b.small][['venue','coin','paid','minute']])

if __name__=='__main__': audit()

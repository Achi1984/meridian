"""Descriptive decomposition only, no further strategy selection."""
import pandas as pd

def run():
    fills=pd.read_csv('fills.csv')
    a=fills.query("mode=='base'").merge(fills.query("mode=='half'"),on=['day','coin','bp'],validate='one_to_one')
    if len(a)*2!=len(fills): raise ValueError('different entries')
    a['direct']=a.net_y*a.amount_x/a.amount_y-a.net_x
    a['size_effect']=a.net_y-a.net_x-a.direct
    if a.loc[a.partial_y.isna(),'direct'].abs().max()>1e-8: raise ValueError('unexplained difference')
    a['week']=pd.to_datetime(a.day).dt.to_period('W').dt.start_time
    a['btc']=a.coin.map(pd.read_csv('events.csv').assign(coin=lambda x:x.inst.str.replace('-USDT-SWAP','USDT')).set_index('coin').btc)
    if a.btc.isna().any(): raise ValueError('missing BTC')
    a[['day','coin','bp','week','btc','partial_y','net_x','net_y','direct','size_effect']].to_csv(
        'attribution.csv',index=False,float_format='%.10f')
    for bp,g in a.groupby('bp'):
        active=g[g.partial_y.notna()]
        w=g.groupby('week').direct.sum()
        print(bp,len(active),sum(active.direct>0),g.direct.sum(),g.size_effect.sum(),w.sum()-w.nlargest(5).sum())
        print(g.groupby(g.btc>=0)[['net_x','net_y','direct']].sum())
if __name__=='__main__': run()

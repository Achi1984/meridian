"""Diagnostic replacement of three retrospectively chosen ALGO winners."""
from compare600 import pd,account,build

def run():
    fills=pd.read_csv('fills.csv',parse_dates=['start']).set_index('start')
    a=build()
    out=[]
    for k,g in a[a.warm].groupby('cost'):
        for market in ('ALGO','mix'):
            d=g if market=='mix' else g[g.symbol==market]
            idx=d.symbol.eq('ALGO')&d.start.isin(fills.index)
            if idx.sum()!=3 or not d.loc[idx,'minutes'].eq(120).all():
                raise ValueError('top three')
            for arm in ('adaptive','shock'):
                for mode in ('tape','omit'):
                    z=d.copy()
                    if mode=='omit':
                        z=z[~idx]
                    else:
                        z.loc[idx,arm]=z.loc[idx,'start'].map(fills['replay' if k==1 else 'stress'])
                    out.append(dict(symbol=market,cost=k,arm=arm,mode=mode,
                       **account(z.assign(maker=z[arm]),2 if market=='mix' else 1)))
    return pd.DataFrame(out)

if __name__=='__main__':
    run().to_csv('sensitivity.csv',index=False,float_format='%.10g')

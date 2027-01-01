"""Frozen inventory and later checks. No portfolio aggregation across strategies."""
from pathlib import Path
import json
from hashlib import sha256
import pandas as pd
import numpy as np

PINS={'inventory.csv':'d79b5e7389de8e902472cb919f0dede5e7e6a493a5af5bc30b09354c1bb18bdd',
      'variants.csv':'518672a6e706be6861432a1c869ba070062f901fa246b1c6acbb3e5332d6720d',
      'fib.json':'cc5d8e04d20cdb6c04abdb52c0a700c9abc6dffcf32ba2cf8a76b34f05491ff4',
      'algo.json':'39f3db46ab5821502fc2c14b97e300ebd6bfa9dc7d09b5a28e47841815c76eca',
      '../qt41-60/walk.csv':'91dee9efc0d185101c1b0b9207f16399b4f5f458f4d41e787e573385d885af0a',
      '../qt41-60/kelly.csv':'a5ad2f2ef29cfde9d56d55d8bb3513934f1d8f166cae7530b70120048db13920'}
ID='strategy_id'
FIB='okx-fib-demo/demo/15m'
ALGO='algo-120/V12.61'
CLASSES={'positiver Rest':'A','konzentriert':'B','nicht positiv':'C',
         'Beleg prüfen':'U','ohne Abschluss':'U','Top 3 offen':'U',
         'geschützt':'P','Forschungsarchiv':'X','Kontrolle zurückgestellt':'X'}

def checked(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=PINS[path]:
        raise ValueError('revised '+path)
    return json.loads(Path(path).read_text()) if path.endswith('.json') else pd.read_csv(path)

def snapshot():
    from inv41 import registry
    a=registry(checked('variants.csv'),checked('inventory.csv'))
    k=checked('../qt41-60/kelly.csv').set_index(ID,verify_integrity=True)
    if not k.index.sort_values().equals(a.index) or len(a)!=314:
        raise ValueError('register mismatch')
    r=a[['unit','review','closed','net_closed','ex_top3','data_utc']].copy()
    r['class']=r.review.map(CLASSES)
    r['qt60_status']=k.status
    r['qt220_ledger']=r.index.isin(checked('../qt41-60/walk.csv')[ID]) | (r.index==FIB)
    if r['class'].isna().any() or set(r.index[r['class']=='A'])!={FIB,ALGO}:
        raise ValueError('unexpected evidence')
    return r.sort_values(['class',ID])

def fib_rows(data):
    rows=[]
    for item in data['demo']:
        if item['frame']!='15m' or item['state']!='closed':
            continue
        net=sum(float(item[key]) for key in ('grossUSDC','entryFeeUSDC','exitFeeUSDC','fundingUSDC'))
        if abs(net-float(item['demoNetUSDC']))>1e-8:
            raise ValueError('demo accounting')
        rows.append((FIB,int(item['exitFillAt']),float(item['demoNetUSDC'])))
    return pd.DataFrame(rows,columns=[ID,'exit','net'])

def ledgers(reg):
    walk=checked('../qt41-60/walk.csv')[[ID,'exit','net']]
    fib=checked('fib.json')
    algo=checked('algo.json')
    if algo['mode']!='paper' or algo['live'] or algo['position'] is not None:
        raise ValueError('changed paper account')
    f=fib_rows(fib)
    if f.exit.duplicated().any() or FIB in set(walk[ID]):
        raise ValueError('duplicate FIB')
    data=pd.concat([walk,f],ignore_index=True)
    for name,g in data.groupby(ID):
        x=reg.loc[name]
        r=g.net
        if len(g)!=x.closed or not np.isfinite(r).all() or x['class']=='P':
            raise ValueError('coverage '+name)
        np.testing.assert_allclose([r.sum(),r.sum()-r.clip(lower=0).nlargest(3).sum()],
                                   [x.net_closed,x.ex_top3],rtol=0,atol=2e-6)
    np.testing.assert_allclose([algo['closed'],algo['net']],reg.loc[ALGO,['closed','net_closed']].astype(float),atol=1e-7,rtol=0)
    return data

def diagnostics(g):
    g=g.sort_values('exit',kind='stable')
    x=g.net.to_numpy()
    days=g.net.groupby(pd.to_datetime(g.exit,unit='ms',utc=True).dt.normalize()).sum()
    path=np.r_[0.,x.cumsum()]
    return dict(n=len(x),net=x.sum(),omit3=np.sort(x)[:-3].sum(),
                dd_units=max(np.maximum.accumulate(path)-path),
                days=len(days),green_days=int((days>0).sum()),omit_day=days.sum()-days.max(),
                latter_half=x[len(x)//2:].sum())

if __name__=='__main__':
    r=snapshot()
    data=ledgers(r)
    r.to_csv('ranking.csv',float_format='%.10g')
    pd.DataFrame([dict(strategy_id=name,**diagnostics(g)) for name,g in data.groupby(ID)]).to_csv(
        'ledger_stats.csv',index=False,float_format='%.10g')
    data[data[ID]==FIB].to_csv('fib_trades.csv',index=False)
    print(r['class'].value_counts(),len(data),data[ID].nunique())

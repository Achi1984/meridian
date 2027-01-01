"""Empirical Kelly diagnostics, no order interface. Input is a reference payoff series."""
import math
import numpy as np
import pandas as pd
from pathlib import Path
from hashlib import sha256
from inv41 import PINS,registry,paired_exit_check

ID='strategy_id'
PINS60={**PINS,'comparison.csv':'4c055a85aa43bbcd3171ddf2a256f22c3fcff2336e917bdb21e5cd6df8470aa2','v12.csv':'cea88e312f0c99963ad9df261b4f94066ac1b12f4aac64e2b151803f8f2498a7','legs.csv':'44ff0f0560cb3c30b31c80cadb376924632caf2c260bf86144bd6e83b604c03d',
    'runner.csv':'133b9e0f4b5196315bf04ec5a6f3bd1219de38a47b643918bdc148502f2c6e0e',
    'targets.csv':'b0303f24bab7468c6a6355bb999e9ab471cc2c5bb33daabe620296c113e4f697',
    'latest.json':'03e78491986964226493cd1b606feabaeda6bc2c9045849fcd7731e2e3bd0d2f'}


def check(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=PINS60[path]:
        raise ValueError('input changed: '+path)


def fraction(returns):
    r=np.asarray(returns,dtype=float)
    if r.ndim!=1 or not len(r) or not np.isfinite(r).all() or min(r)<=-1:
        raise ValueError('invalid returns')
    if math.fsum(r)<=0:
        return 0.
    if math.fsum(r/(1+r))>=0:
        return 1.
    # Safeguarded Newton root of the derivative of expected log wealth.
    lo,hi,x=0.,1.,.5
    for _ in range(90):
        d=r/(1+x*r)
        slope=math.fsum(d)
        if slope==0 or hi-lo<1e-13:
            return x
        if slope>0:
            lo=x
        else:
            hi=x
        candidate=x+slope/float(d@d)
        x=candidate if lo<candidate<hi else (lo+hi)/2
    raise ArithmeticError('root did not converge')


def walk(trades):
    """Incremental half-open knowledge boundary. No sizing from unfinished trades."""
    if trades.empty or not np.isfinite(trades[['entry','exit','net']].to_numpy()).all():
        raise ValueError('missing ledger')
    if (trades.entry>=trades.exit).any() or trades.duplicated(['entry','exit','net']).any():
        raise ValueError('timestamps or duplicate')
    x=trades.sort_values(['entry','exit'],kind='stable')
    pl=x.net.to_numpy(dtype=float)
    closed=x.exit.to_numpy()
    rows=[]
    for t in x.itertuples():
        prior=pl[closed<t.entry]
        f=fraction(prior/1000) if len(prior)>=30 else None
        rows.append(dict(entry=t.entry,exit=t.exit,prior=len(prior),net=t.net,
                    quarter=None if f is None else f/4,
                    scaled=None if f is None else f*t.net/4))
    return pd.DataFrame(rows).astype({'quarter':float,'scaled':float})


def datasets():
    for path in [*PINS,'comparison.csv','v12.csv','legs.csv','runner.csv']:
        check(path)
    d=registry(pd.read_csv('variants.csv'),pd.read_csv('inventory.csv'))
    e=pd.read_csv('exits.csv')
    paired_exit_check(e,d)
    legs=pd.read_csv('legs.csv')
    mapping={'ALGO-120':'algo-120/V12.61','ALGO-240':'algo-240/V12.67','WLD':'wld-breakout-forward/baseline'}
    legs[ID]=legs.strategy.map(mapping)
    z=legs.query("leg=='exit'").rename(columns={'start':'entry','model':'exit_ms'})
    a=e.merge(z[[ID,'entry','exit_ms','receipt_or_log']],on=[ID,'exit_ms'],validate='one_to_one')
    if len(a)!=len(e):
        raise ValueError('unpaired exits')
    a['exit']=a[['exit_ms','receipt_or_log']].max(axis=1)
    return d,pd.concat([pd.read_csv('comparison.csv'),pd.read_csv('v12.csv'),pd.read_csv('runner.csv'),a[[ID,'entry','exit','net']]],ignore_index=True)


def audit(d,ledger):
    if not d.index.is_unique or ledger[ID].isna().any() or set(ledger[ID])-set(d.index):
        raise ValueError('identity')
    records=[]
    paths=[]
    for name,row in d.iterrows():
        record=dict(strategy_id=name,group=row.group,kind=row.type,as_of=row.data_utc,
                    closed=row.closed,status='missing_ledger',operational=False)
        records.append(record)
        if row.group=='Geschützt' or 'M19.183' in name:
            record.update(status='protected')
            continue
        if row.closed==0:
            record.update(status='empty')
            continue
        if row.usable!=True or pd.isna(row.closed) or pd.isna(row.data_utc):
            record.update(status='unverified')
            continue
        g=ledger[ledger[ID]==name]
        if g.empty:
            continue
        g=g[g.exit<=pd.Timestamp(row.data_utc).timestamp()*1000+999]
        if (len(g)!=row.closed or not math.isclose(g.net.sum(),row.net_closed,abs_tol=1e-7)
                or not math.isclose(g.net.sum()-g.net.clip(lower=0).nlargest(3).sum(),row.ex_top3,abs_tol=1e-7)):
            raise ValueError('reconciliation '+name)
        p=walk(g)
        paths.append(p.assign(strategy_id=name))
        f=fraction(g.net.to_numpy()/1000)
        valid=p.quarter.notna()
        record.update(status='short_history' if len(g)<30 else 'diagnostic',
             full=f,quarter=f/4,net=g.net.sum(),eligible=int(valid.sum()),
             unscaled_same_trades=p.loc[valid,'net'].sum(min_count=1),
             constant_quarter=p.loc[valid,'net'].sum(min_count=1)/4,
             scaled_same_trades=p.loc[valid,'scaled'].sum(min_count=1))
    return pd.DataFrame(records),pd.concat(paths,ignore_index=True) if paths else pd.DataFrame()


if __name__=='__main__':
    summary,detail=audit(*datasets())
    summary.to_csv('kelly.csv',index=False,float_format='%.10g')
    detail.to_csv('walk.csv',index=False,float_format='%.12g')

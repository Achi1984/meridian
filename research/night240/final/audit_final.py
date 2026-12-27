"""Offline cross-check. Run with PYTHONPATH pointing at scripts/m19100 and ../f."""
from pathlib import Path
import math
import sys
import pandas as pd
import numpy as np
from test_control240 import archive, guard, QUARTER, bounds, read

HERE = Path(__file__).resolve().parent


def drawdown(values):
    equity = np.r_[1000., values]
    if not np.isfinite(equity).all():
        raise ValueError('invalid equity')
    return 100 * (1-equity/np.maximum.accumulate(equity)).max()


def path(rows,spot,perp,fund,carry,bp):
    cash = 1000.
    marks,closed = [],[]
    missing = 0
    fee = bp/10000
    last = -1
    for r in rows.itertuples():
        a,b = r.entry_ms,r.exit_ms
        if not last<=a<b or b-a!=(672 if carry else 4)*QUARTER:
            raise ValueError('time')
        last = b
        times = np.arange(a,b+1,QUARTER)
        prices = spot.reindex(times)
        valid = prices[1].notna() & prices[5].gt(0)
        if not valid.iloc[0] or not valid.iloc[-1]:
            raise ValueError('unpriced trade')
        leg = min(cash,1000)/(1+fee)/(2 if carry else 1)
        ratio = prices[1].values/prices[1].iloc[0]
        delta = leg*(ratio-1-fee*(1+ratio))
        if carry:
            futures = perp.loc[times]
            valid &= futures[5].gt(0)
            q = leg/futures[1].iloc[0]
            booked = fund.loc[a+1:b,2]
            if len(booked)!=21:
                raise ValueError('funding gap')
            credit = booked*perp.loc[booked.index,1]*q
            delta += credit.reindex(times,fill_value=0).cumsum().values
            delta += leg*(1-fee)-q*futures[1].values*(1+fee)
        if not valid.iloc[0] or not valid.iloc[-1] or not math.isclose(delta[-1],r.net if carry else r.pnl,abs_tol=1e-7):
            raise ValueError('settlement mismatch')
        missing += int((~valid).sum())
        marks.extend(cash+delta[valid.values])
        cash += delta[-1]
        closed.append(cash)
    return cash-1000,drawdown(closed),drawdown(marks),len(marks),missing


def risks(detail):
    guard()
    trades = pd.read_csv(detail)
    proxy = read('cascadetrades225')
    proxy['entry_ms'] = proxy.exit_ms-4*QUARTER
    proxy['era'] = proxy.period
    proxy['rule'] = 'proxy'
    rows = []
    for c in ('BTC','ETH'):
        books = [archive(c,k) for k in ('spot','perp','fund')]
        for carry,ledger in [(True,trades),(False,proxy)]:
            for (p,bp,rule),group in ledger[ledger.symbol==c].groupby(['era','bp','rule']):
                start,end = bounds(p)
                if group.entry_ms.min()<start or group.exit_ms.max()>=end:
                    raise ValueError('window')
                metrics = path(group,*books,carry,bp)
                rows.append([c,p,bp,rule,len(group),*metrics])
    return pd.DataFrame(rows,columns='coin period bp rule n net closed_dd exit_dd marks missing_or_zero'.split())


def compare():
    guard()
    old = read('scores210')
    old = old[old['period'].isin(['2022-23','2024-26']) & old.base.isin(['algo','183'])]
    new = pd.read_csv(HERE.parent/'e/windows235.csv')
    keys = ['venue','period','bp','base']
    metrics = ['net','closed_dd','ex5']
    ref = old[old.variant=='original'][keys+metrics]
    frozen = read('losses215').rename(columns={'drawdown':'closed_dd'})
    pd.testing.assert_frame_equal(ref.set_index(keys).sort_index(),frozen[keys+metrics].set_index(keys).sort_index())
    joined = pd.concat([old[old.variant.isin(['original','atr','six'])][keys+['variant']+metrics],
                        new[new.period.isin(['2022-23','2024-26'])].rename(columns={'extra':'variant'})[keys+['variant']+metrics]])
    joined = joined.merge(ref,on=keys,suffixes=('','_ref'),validate='many_to_one')
    for k in metrics:
        joined['delta_'+k] = joined[k]-joined[k+'_ref']
    return joined.sort_values(keys+['variant'])


if __name__=='__main__':
    compare().to_csv('comparison.csv',index=False,float_format='%.6f')
    risks(sys.argv[1]).to_csv('risk.csv',index=False,float_format='%.6f')

"""M15.44–45, plan #2489. Run in scripts/m1545 with M15.40 rows.

Sizes scale the reference fill and all subsequent flows linearly. This
holds execution prices fixed and gives no benefit for smaller bid impact.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0,'../m1530')
from run30 import custom, START, END, interval, save, _weekly

STEP = 900000


def size(day, bars):
    """97 settled closes, ending 15 minutes before entry. Require all bars."""
    entry = pd.Timestamp(day, tz='UTC').value // 10**6
    try:
        # Last bar opens at -30 minutes, first at -24 hours 30 minutes.
        stamps = [entry-i*STEP for i in range(98,1,-1)]
        closes = np.array([float(bars[k if k in bars else str(k)][1]) for k in stamps])
    except (KeyError,IndexError,TypeError,ValueError):
        return np.nan, np.nan
    if not np.isfinite(closes).all() or closes.min()<=0:
        return np.nan, np.nan
    sigma = float(np.diff(np.log(closes)).std(ddof=1))
    return sigma, 250. if sigma<=.01 else 2.5/sigma


def account(entries, rule, bp, slip, omit):
    """Equal is an ex-post diagnostic mean over this scenario's eligible trades."""
    subset = [(r,n) for r,n in entries if not omit or not r['day'].startswith('2025')]
    if not subset:
        raise ValueError('No complete sizing history for this scenario')
    mean = float(np.mean([n for _,n in subset]))
    curve = np.zeros((END-START).days*24+1)
    occupied, trades = [], []
    for r, dynamic in subset:
        nominal = {'fixed':250., 'dynamic':dynamic, 'equal':mean}[rule]
        h = (pd.Timestamp(r['day'])-START).days*24
        occupied = [(t,v) for t,v in occupied if t>h]
        if len(occupied)>=4 or 5000+curve[:h+1].sum()<sum(v for t,v in occupied)+nominal*(1+bp/10000):
            raise ValueError('Unmatched trade set: position or collateral limit')
        signals = r['warnings']['alert']
        at = signals[0]+1 if r['bucket']!='same' and signals else 120
        pnl,m,why = custom(r['book'], at, bp, slip)
        scale = nominal/250
        occupied.append((h+len(pnl)-1, nominal))
        curve[h:h+len(pnl)] += scale*np.diff(pnl,prepend=0.)
        legs = {key:m[key]*scale for key in ('price','credit','fees','net')}
        trades.append(dict(rule=rule,coin=r['coin'],day=r['day'],nominal=nominal,
                           reason=why,hour=m['hour'],**legs))
    z = pd.DataFrame(trades)
    eq = np.r_[5000.,5000+curve.cumsum()]
    w = _weekly(z)
    np.testing.assert_allclose(w.sum(),eq[-1]-5000,atol=1e-7)
    return z, dict(rule=rule,bp=bp,slip=slip,omit2025=omit,n=len(z),
                   exposure=z.nominal.sum(),net=w.sum(),
                   dd=100*(1-eq/np.maximum.accumulate(eq)).max(),
                   ex5=w.sum()-sum(sorted(w[w>0])[-5:]))


def run(rows, prices):
    panel = pd.concat([pd.read_csv(x,usecols=['coin','day','age','status','phase'])
                       for x in Path('../m1485').glob('panel????.csv')])
    phases = panel.query("age==30 and status=='ok'").set_index(['coin','day']).phase
    features, entries = [], []
    for r in sorted(rows,key=lambda x:(x['day'],-x['volume'],x['coin'])):
        c,d = r['coin'],r['day']
        sigma,n = size(d,prices.get(c,{}))
        features.append(dict(coin=c,day=d,sigma=sigma,dynamic=n,phase=phases.loc[(c,d)]))
        if np.isfinite(n):
            entries.append((r,n))
    f = pd.DataFrame(features)
    save(f,'size_features')
    results, ledgers = [], {}
    for rule in ('fixed','dynamic','equal'):
        for omit in (False,True):
            for bp,slip in [(7,0),(14,0),(14,50)]:
                z,res = account(entries,rule,bp,slip,omit)
                results.append(res)
                if bp==7 and not omit:
                    ledgers[rule] = z
    out = pd.DataFrame(results)
    np.testing.assert_allclose(out.query("rule=='dynamic'").exposure,
                               out.query("rule=='equal'").exposure)
    baseline = pd.read_csv('../m1540/trades.csv').query("rule=='conditional'").set_index('coin')
    fixed = ledgers['fixed']
    np.testing.assert_allclose(baseline.loc[fixed.coin].net,fixed.net,atol=1e-7,rtol=0)
    save(out,'size_runs')
    z = pd.concat(ledgers.values()).merge(f,on=['coin','day'],validate='many_to_one')
    save(z,'size_trades')
    save(z.groupby(['rule','phase']).agg(n=('net','size'),net=('net','sum'),
        exposure=('nominal','sum'),wins=('net',lambda x:(x>0).sum())).reset_index(),'size_phases')
    save(pd.DataFrame([dict(base=k,**interval(ledgers[k],ledgers['dynamic'],False))
                       for k in ('fixed','equal')]),'size_intervals')
    return out

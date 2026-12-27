"""Independent audit of M21.151–200 from daily closing balances, not model logic."""
from itertools import product
from pathlib import Path
from statistics import covariance, fmean, quantiles, variance
import math
import sys

import numpy as np
import pandas as pd

KEY = ['era', 'mult', 'signal_lag', 'core_open']
CALENDAR = {'early': ('2016-01-04','2019-12-31',1006,48),
            'late': ('2020-01-02','2026-11-30',1736,83)}


def band(delta, width):
    n = len(delta)
    index = np.random.default_rng(2151).integers(n, size=(10000, math.ceil(n/width)))
    if width>1:
        index = np.column_stack([(index[:,j]+k)%n for j in range(index.shape[1])
                                 for k in range(width)])[:,:n]
    samples = np.asarray(delta)[index].sum(axis=1)/n
    bounds = quantiles(samples.tolist(), n=40, method='inclusive')
    return bounds[0],bounds[-1]


def drawdown(values):
    high,loss = values[0],0.
    for value in values:
        high = max(high,value)
        loss = max(loss,(high-value)/high)
    return 100*loss


def audit(rows):
    prev_c,prev_s = 600.,400.
    ca,sa,ret,balances = [],[],[],[1000.]
    last = {}
    peaks = []
    for stamp,c,s,f,p in rows:
        if not (0<=p<=1+1e-8 and all(math.isfinite(x) and x>0 for x in (c,s,f))):
            raise ValueError('invalid closing observation')
        ca.append((c-prev_c)/balances[-1])
        sa.append((s-prev_s)/balances[-1])
        ret.append((c+s)/balances[-1]-1)
        balances.append(c+s)
        prev_c,prev_s = c,s
        last[stamp[:7]] = (c+s,f)
        peaks.append(p)
    var = variance(ret)
    if var<=0:
        raise ValueError('variance not positive')
    core_share = 100*covariance(ca,ret)/var
    sat_share = 100*covariance(sa,ret)/var
    prev,control = 1000.,1000.
    changes,adv = [],[]
    for value,ref in last.values():
        changes.append(value-prev)
        adv.append(100*(value/prev-ref/control))
        prev,control = value,ref
    ex5 = math.fsum(min(0,x) if j<5 else x for j,x in enumerate(sorted(changes,reverse=True)))
    cagr = 100*math.expm1(math.log(prev/1000)*12/len(last))
    dd = drawdown(balances)
    low,high = band(adv,1)
    bl,bh = band(adv,3)
    return dict(net=prev-1000,cagr_pct=cagr,dd_pct=dd,ex5=ex5,core_share=core_share,
                sat_share=sat_share,peak_pct=max(peaks)*100,over_days=sum(x>.4+1e-10 for x in peaks),
                passed=cagr>=12 and dd<15 and ex5>0 and low>0,low_pp=low,high_pp=high,
                mean_pp=fmean(adv),block_low=bl,block_high=bh,months=len(last))


def compare(label,actual,expected):
    if not math.isclose(float(actual),float(expected),abs_tol=1e-6,rel_tol=0):
        raise ValueError((label,actual,expected))


def run(out):
    keys = KEY+['model']
    scores = pd.read_csv(out/'scores.csv').set_index(keys,verify_integrity=True)
    daily = pd.read_csv(out/'daily.csv',dtype={'date':str})
    prior = Path(__file__).resolve().parents[1]/'m21101'
    refs = [pd.read_csv(prior/(name+'.csv')).query("mode=='day1'").set_index(KEY,verify_integrity=True)
            for name in ('scores','risk')]
    models = scores.index.get_level_values('model').unique()
    expected = set(product(CALENDAR,(1,2),(2,3),(1,2),models))
    if len(models)!=7 or 'base' not in models or set(scores.index)!=expected:
        raise ValueError('scores coverage')
    required = {'net','cagr_pct','dd_pct','ex5','core_share','sat_share','peak_pct','over_days','passed','low_pp'}
    if not required<=set(scores.columns):
        raise ValueError(required-set(scores.columns))
    if daily[keys].isna().any().any():
        raise ValueError('missing key')
    for key,g in daily.groupby(keys):
        expected.remove(key)
        start,end,n,m = CALENDAR[key[0]]
        if (len(g)!=n or not g.date.is_monotonic_increasing or not g.date.is_unique
                or g.date.iloc[0]!=start or g.date.iloc[-1]!=end or '2020-09-04' in set(g.date)):
            raise ValueError(('calendar',key))
        values = audit(g[['date','core','sat','full','peak']].itertuples(index=False,name=None))
        compare('month count',values['months'],m)
        for field,v in values.items():
            if field in scores.columns:
                compare((key,field),v,scores.at[key,field])
            if key[-1]=='base':
                for ref in refs:
                    if field in ref.columns:
                        compare(('day1',key,field),v,ref.at[key[:-1],field])
    if expected:
        raise ValueError('missing daily panels')
    print(len(scores),'independent daily reconciliations and 16 original day1 cases verified')


if __name__=='__main__':
    run(Path(sys.argv[1]))

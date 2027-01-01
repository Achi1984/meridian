"""Existing rules only. Model targets, minute proxies and portfolio stress remain separate."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from kelly import check
from algo51 import probe
from execution40 import mt
from mt31 import exposure


def allocations():
    check('targets.csv')
    x=pd.read_csv('targets.csv')
    if (len(x)!=143 or x.duplicated(['era','first_open']).any() or
        not np.allclose(x.RE134,(x.risk-.25).clip(lower=.25))):
        raise ValueError('target mismatch')
    y=x[['era','first_open']].copy()
    for symbol in ['SPY','QQQ','GLD']:
        y[symbol]=100*x.RE134/3
    y['etf_cash']=100*(1-x.RE134)
    y['btc_usd_goal']=50*x.trend
    return y


def proxy(entry,exit,side,funding,bp):
    if (not np.isfinite([entry,exit,side,funding,bp]).all() or
            min(entry,exit)<=0 or side not in (-1,1) or bp<0):
        raise ValueError('invalid inputs')
    ratio=exit/entry
    return 1000*(side*(ratio-1)-(1+ratio)*bp/10000)-funding


def pairs():
    check('legs.csv')
    check('exits.csv')
    legs=pd.read_csv('legs.csv').query("strategy=='ALGO-120'")
    exits=pd.read_csv('exits.csv').query("strategy_id=='algo-120/V12.61'")
    if len(legs)!=18 or len(exits)!=9 or legs[['quote_price','exchange_fill']].notna().any().any():
        raise ValueError('review new evidence')
    out=[]
    for key,g in legs.groupby('start'):
        a,b=[g[g.leg==leg].iloc[0] for leg in ['entry','exit']]
        if a.side!=-b.side or a.receipt_or_log>=b.receipt_or_log:
            raise ValueError('invalid chronology')
        x=exits[exits.exit_ms==b.model]
        if len(x)!=1:
            raise ValueError('unpaired')
        t=x.iloc[0]
        if abs(proxy(a.reference,b.reference,a.side,t.funding_paid,7)-t.net)>1e-8:
            raise ValueError('model discrepancy')
        out.append(dict(start=key,entry=a.minute_open,exit=b.minute_open,side=a.side,
            funding=t.funding_paid,model=t.net,delay_in_min=a.delay_min,delay_out_min=b.delay_min,
            proxy7=proxy(a.minute_open,b.minute_open,a.side,t.funding_paid,7),
            proxy14=proxy(a.minute_open,b.minute_open,a.side,t.funding_paid,14)))
    return pd.DataFrame(out)


def comparison():
    check('latest.json')
    sample,ledger=json.loads(Path('latest.json').read_text())
    if (ledger['event_count'] or not ledger['flat'] or ledger['state']['live'] or
            ledger['state']['closed']!=9 or sample['raw']['signal'] is not None):
        raise ValueError('review new observations')
    data=mt()
    w=json.loads(Path('mtlatest.json').read_text())['weights']
    shorts=exposure(w)['short_abs_pct_by_group']
    return dict(paper=ledger['state'],book=probe(sample),verified_fill_result=None,mt=data,
        common_names={k:w[k] for k in ['SPY','QQQ','BTC']},
        korea_etf_weight=w['EWY'],gold_instruments=['GLD','XAU'],
        daily_short_cost_per_extra_1pp_on_1000={k:1000*v/100*.01/365 for k,v in shorts.items()},
        joint_return=None)


if __name__=='__main__':
    allocations().to_csv('allocation.csv',index=False,float_format='%.9f')
    pairs().to_csv('proxies.csv',index=False,float_format='%.10f')
    Path('joint.json').write_text(json.dumps(comparison(),indent=2,allow_nan=False)+'\n')

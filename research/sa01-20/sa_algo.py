"""SA06–10, SA18. Pinned research data only. No trading interface."""
from decimal import Decimal as D
from pathlib import Path
import json
from statistics import median
import pandas as pd


def sweep(levels, n):
    if type(n) is not int or n <= 0:
        raise ValueError('contracts')
    total, left = D(0), n
    for px, qty in levels:
        take = min(left, qty)
        total += take * px
        left -= take
        if not left:
            return total/n
    raise ValueError('depth')


def validate(book):
    sides=[]
    for side, sign in [('asks',1),('bids',-1)]:
        levels=[(D(p),D(q)) for p,q in book[side]]
        if not levels or any(not v.is_finite() or v<=0 for pair in levels for v in pair):
            raise ValueError('bad level')
        if any(q != int(q) for _,q in levels):
            raise ValueError('fractional quantity')
        if any(sign*(b[0]-a[0])<=0 for a,b in zip(levels,levels[1:])):
            raise ValueError('order')
        sides.append(levels)
    if sides[0][0][0]<=sides[1][0][0]:
        raise ValueError('crossed')
    return sides


def first(books, receipt, side, n):
    if side not in ('asks','bids'):
        raise ValueError('side')
    candidates=sorted((b for b in books if b['request']>=receipt),key=lambda b:b['request'])
    if not candidates or candidates[0]['request']>receipt+60000:
        raise ValueError('no book')
    b=candidates[0]
    if len(candidates)>1 and candidates[1]['request']==b['request']:
        raise ValueError('ambiguous')
    if not (receipt<=b['asof']<=b['received']<=receipt+60000 and b['request']<=b['received']):
        raise ValueError('timing')
    return sweep(validate(b)[side=='bids'],n)


def paired(books, entry, exit_, contracts, funding):
    if exit_<=entry or not D(funding).is_finite():
        raise ValueError('pair')
    buy=first(books,entry,'asks',contracts)
    sell=first(books,exit_,'bids',contracts)
    return 10*contracts*(sell-buy-D('0.0007')*(buy+sell))-D(funding)


def report():
    state=json.loads(Path('algo_state.json').read_text())
    legs=pd.read_csv('legs.csv').query("strategy=='ALGO-120'")
    exits=pd.read_csv('exits.csv').query("strategy_id=='algo-120/V12.61'")
    if not (state['mode']=='paper' and state['closed']==len(exits)==9 and
            abs(state['net']-exits.net.sum())<1e-8 and state['position'] is None and
            len(legs)==18 and set(legs.leg)=={'entry','exit'} and
            legs.groupby(['start','leg']).size().eq(1).all() and legs.start.nunique()==9 and
            set(legs[legs.leg=='exit'].model)==set(exits.exit_ms)):
        raise ValueError('inconsistent snapshot')
    books=json.loads(Path('books.json').read_text())
    legs=legs.sort_values('model')
    missing=sum(not any(x<=b['request']<=x+60000 for b in books) for x in legs.receipt_or_log)
    if missing!=18 or legs[['quote_price','exchange_fill']].notna().any().any():
        raise ValueError('review new evidence')
    # Capacity probe, never attached to an earlier signal. Round down at best ask.
    spreads=[]
    reasons={}
    for b in books:
        try:
            ask,bid=validate(b)
            n=int(D(1000)/(10*ask[0][0]))
            a=first([b],b['request'],'asks',n)
            z=first([b],b['request'],'bids',n)
            spreads.append(float((a-z)/a*10000))
        except ValueError as exc:
            reasons[str(exc)]=reasons.get(str(exc),0)+1
    mt=set(dict(json.loads(Path('now.json').read_text())['curve']))
    algo=set(pd.to_datetime(exits.exit_ms,unit='ms',utc=True).dt.strftime('%Y-%m-%d'))
    re=set(pd.read_csv('daily.csv.gz',usecols=['date']).date)
    return dict(model_net=state['net'],closed=state['closed'],until_ms=state['observed_until'],
                entry_delay_median_min=median(legs[legs.leg=='entry'].delay_min),
                absent_book_legs=int(missing),complete_pairs=0,executable_net=None,
                later_books=len(books),both_sides=len(spreads),excluded=reasons,
                median_round_trip_bp_before_fees=median(spreads) if spreads else None,
                mt_algo_exit_dates=sorted(mt&algo),joint_dates=sorted(mt&algo&re),
                joint_portfolio=None)


if __name__=='__main__':
    print(json.dumps(report(),indent=2))

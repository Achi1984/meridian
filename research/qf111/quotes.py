"""Indicative liquidation cash flows. A quote is never evidence of a fill."""
from decimal import Decimal
from math import isfinite
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf101'))
from depth import MIN, SPEC, _levels


def _quote(rows, arm, side, contracts, known, strict):
    asset,unit,fee=SPEC[arm]
    key='bids' if side==1 else 'asks'
    base=dict(status='no_book',side=key,contracts=contracts,unit=unit,
              fill=None,actual_slippage=None)
    start=known//MIN*MIN
    deadline=start+MIN-1 if strict else known+MIN
    candidate=None
    conflict=False
    try:
        for r in rows:
            slot=r['ms']
            if type(slot)!=int or slot%MIN:
                raise ValueError('bad slot')
            if not start<=slot<=deadline:
                continue
            b=r['obs'].get(asset+':book')
            if b is None:
                continue
            req=b['request']
            if type(req)!=int:
                raise ValueError('unknown request clock')
            if not known<req<=deadline:
                continue
            if candidate is None or req<candidate[0]:
                candidate=(req,r,b)
                conflict=False
            elif req==candidate[0] and (b!=candidate[2] or r['start']!=candidate[1]['start']):
                conflict=True
        if candidate is None:
            return base
        req,r,b=candidate
        base['request']=req
        slot=r['ms']
        if (conflict or r['schema']!=1 or 'gap' in b
                or any(type(t)!=int for t in (r['start'],b['asof'],b['received']))
                or not slot<=r['start']<=req<slot+MIN
                or not req<=b['received']<=deadline
                or not known<b['asof']<=b['received']):
            raise ValueError('invalid first book')
        base.update(asof=b['asof'],received=b['received'],delay_ms=b['received']-known)
        asks,bids=_levels(b,'asks'),_levels(b,'bids')
        if asks[0][0]<=bids[0][0]:
            raise ValueError('crossed')
        levels=bids if side==1 else asks
        remaining=contracts
        gross=Decimal(0)
        for price,size in levels:
            take=min(remaining,size)
            gross+=take*unit*price
            remaining-=take
            if not remaining:
                break
        if remaining:
            return dict(base,status='insufficient_depth',missing_contracts=remaining)
        average=gross/(contracts*unit)
        # Bid/ask crossing and market impact are already in the weighted price.
        numbers=dict(vwap=average,notional=gross,fee=gross*fee,
                     impact_bp=side*10000*(1-average/levels[0][0]),
                     net=side*gross-gross*fee)
        if not all(isfinite(float(v)) for v in numbers.values()):
            raise ValueError('invalid metrics')
        return dict(base,status='quoted',**{k:float(v) for k,v in numbers.items()})
    except (ValueError,TypeError,KeyError,AttributeError,ArithmeticError,IndexError):
        return dict(base,status='invalid_book')


def compare_quotes(books,arm,side,contracts,early,late):
    """Compare equal amounts in one clock window per endpoint. No funding model."""
    if (arm not in SPEC or type(side)!=int or side not in (-1,1)
            or arm!='WLD' and side!=1 or type(contracts)!=int or contracts<=0
            or type(early)!=int or type(late)!=int or not 0<=early<late):
        raise ValueError('invalid exit pair')
    books=list(books)
    result={}
    for mode in ('strict','diagnostic'):
        a,b=(_quote(books,arm,side,contracts,t,mode=='strict') for t in (early,late))
        status='unavailable'
        delta=None
        if a['status']==b['status']=='quoted':
            if a['request']==b['request'] or a['asof']==b['asof']:
                status='same_book'
            elif a['received']>=late:
                status='not_early'
            else:
                status='paired'
                delta=a['net']-b['net']
        result[mode]=dict(early=a,late=b,status=status,net_delta=delta)
    return result

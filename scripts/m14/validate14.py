"""M14.05. Pure offline reconciliation, no order, read or write interfaces."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import re

MODEL = 'M13.85-MIX-500x2'
START = datetime(2026,12,25,tzinfo=timezone.utc)
LIMIT = datetime(2026,12,31,23,59,59,999999,tzinfo=timezone.utc)
DURATION = timedelta(hours=120)
ZERO = Decimal(0)
TOL = Decimal('0.000001')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def stamp(s):
    require(isinstance(s,str) and s.endswith('Z'), 'UTC Z required')
    d = datetime.fromisoformat(s[:-1] + '+00:00')
    require(START <= d <= LIMIT, 'outside frozen window')
    return d

def amount(v, positive=False):
    require(isinstance(v,str), 'decimal string required')
    try:
        x = Decimal(v)
    except InvalidOperation as exc:
        raise ValueError('bad number') from exc
    require(x.is_finite() and abs(x) < 10**12 and (not positive or x>0), 'bad amount')
    return x

def verify(signals, fills, settlements, accounts):
    """Check all supplied records or raise. Never approve a model."""
    planned = {}
    seen = set()
    for r in signals:
        venue, coin, fire = r['venue'],r['coin'],stamp(r['entry'])
        require(venue in ('OKX','Binance') and re.fullmatch('[A-Z0-9]+USDT',coin), 'instrument')
        require(fire == fire.replace(hour=0,minute=0,second=0,microsecond=0)
                and fire + DURATION <= LIMIT, 'incomplete horizon')
        key = f'{MODEL}/{venue}/{coin}/{fire.date()}'
        require(key == r['id'] and key not in planned, 'unexpected signal')
        planned[key] = (fire,amount(r['qty'],True),[],[])
    require(planned, 'empty manifest')
    for records, position in [(fills,2),(settlements,3)]:
        for r in records:
            key, uid = r['id'],r['event']
            require(isinstance(uid,str) and uid.strip() and uid not in seen and key in planned,'unmatched event')
            seen.add(uid)
            t = stamp(r['time'])
            require(planned[key][0] <= t <= planned[key][0]+DURATION, 'outside trade window')
            planned[key][position].append((t,r))
    matched = set()
    for a in accounts:
        k = a['id']
        require(k in planned and k not in matched, 'unexpected account line')
        matched.add(k)
        fire, target, legs, payments = planned[k]
        legs.sort(key=lambda pair: pair[0])
        require(len(legs)>=2 and legs[0][0]==fire and legs[-1][0]>fire, 'missing fills')
        left = gross = costs = ZERO
        for i,(t,r) in enumerate(legs):
            require(r['side']==('sell' if i==0 else 'buy'), 'side')
            q,p = amount(r['qty'],True),amount(r['price'],True)
            if i==0:
                qt = stamp(r['quote'])
                require(t-timedelta(seconds=1)<=qt<t,'quote time')
                require(q==target and q<=amount(r['bid_qty'],True)
                        and p==amount(r['bid'],True)<amount(r['ask'],True), 'entry mismatch')
                left,gross = q,p*q
            else:
                require(left>0 and t>fire, 'closed trade')
                left -= q
                gross -= p*q
            costs += amount(r['fee'])
        require(left==0, 'unbalanced fills')
        require(type(a['count']) is int and len(payments)==a['count'], 'funding count')
        funding = ZERO
        for t,r in payments:
            require(fire<t<=legs[-1][0], 'funding outside holding time')
            # At equal timestamps, funding precedes the closing buy.
            exposure = target-sum((amount(leg['qty']) for at,leg in legs[1:] if at<t),ZERO)
            cash = amount(r['cash'])
            expected = exposure*amount(r['mark'],True)*amount(r['rate'])
            require(abs(cash-expected)<=TOL,'funding mismatch')
            funding += cash
        for field,value in [('fees',costs),('funding',funding),('net',gross-costs+funding)]:
            require(abs(value-amount(a[field]))<=TOL,field)
    require(matched == set(planned), 'missing reconciliation')
    return {'reconciled':len(matched),'approved':False,'status':'quality_only'}

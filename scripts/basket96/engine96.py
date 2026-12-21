"""One 5,000 USDT long-only simulation, no exchange or order interface.

All entry decisions use data through i-1. Settle existing positions before
opening new ones. Reserve principal plus entry costs. Funding can reduce
free cash below zero, in which case entries stop until cash is released.
The caller verifies exchange-specific funding coverage before advance().
"""
from copy import deepcopy
from math import fsum, isclose, isfinite
from statistics import median

from paper import BAR, FEE, fingerprint, signal

COINS = ('ALGO','ICP','ENA','LTC','ETC')
MARKETS = COINS + ('BTC',)
MODES = ('fixed','adaptive','btc','corr','combined')
MINUTES = (240,480,720,1440)


def seed(start_ms,mode='fixed',minutes=480):
    s = dict(start=start_ms,next=start_ms,mode=mode,minutes=minutes,initial=5000,
             live=False,positions={},cash=5000.,equity=5000.,net=0.,stress=0.,
             cost=0.,funding=0.,closed=0,blocked=0,peak=5000.,max_dd=0.,tail=None,
             equity_stress=5000.,equity_cost=0.)
    validate(s)
    return s


def same(x,y):
    return isclose(x,y,abs_tol=1e-7,rel_tol=1e-11)


def validate(s):
    if (s['live'] is not False or s['initial']!=5000 or s['mode'] not in MODES
            or s['minutes'] not in MINUTES or s['next']<s['start']
            or any(type(s[k])!=int or s[k]%BAR for k in ('start','next'))
            or any(type(s[k])!=int or s[k]<0 for k in ('blocked','closed'))
            or any(not isfinite(s[k]) for k in ('cash','equity','net','stress','funding',
                        'cost','peak','max_dd','equity_stress','equity_cost'))
            or s['peak']<max(s['initial'],s['equity']) or s['cost']<0
            or s['max_dd']+1e-8<100*(1-s['equity']/s['peak'])
            or not same(s['stress'],s['net']-s['cost'])):
        raise ValueError('invalid portfolio')
    if s['next']>s['start'] and (not isinstance(s['tail'],dict) or set(s['tail'])!=set(MARKETS)):
        raise ValueError('missing checkpoint')
    free = s['initial']+s['net']
    equity = s['cash']
    cost = s['cost']
    for coin,p in s['positions'].items():
        if (coin not in COINS or type(p['at'])!=int or p['at']%BAR
                or not s['start']<=p['at']<s['next']<=p['at']+s['minutes']*60000
                or not 0<p['amount']<=1000 or not p['entry']>0 or not p['mark']>0
                or not same(p['entry_fee'],p['amount']*FEE)
                or not same(p['qty']*p['entry'],p['amount'])):
            raise ValueError('invalid position')
        free -= p['amount']+p['entry_fee']+p['funding']
        equity += p['qty']*p['mark']*(1-FEE)
        cost += p['entry_fee']+p['qty']*p['mark']*FEE
    if not (same(s['cash'],free) and same(s['equity'],equity)
            and same(s['equity_cost'],cost) and same(s['equity_stress'],equity-cost)):
        raise ValueError('ledger discrepancy')


def strength(b,i):
    return b[i-1]['volume']/median(x['volume'] for x in b[i-97:i-1])


def correlated(a,b,i):
    # Pearson correlation on 96 closed 15m returns. Unknown risk is blocked.
    def centered(series):
        r = [series[k]['close']/series[k-1]['close']-1 for k in range(i-96,i)]
        mu = fsum(r)/96
        return [v-mu for v in r]
    x,y = centered(a),centered(b)
    denom = (fsum(v*v for v in x)*fsum(v*v for v in y))**.5
    return denom==0 or fsum(u*v for u,v in zip(x,y)) >= .75*denom


def checkpoint(bars,rates,i):
    return {c:fingerprint(bars[c][i-97:i],rates[c]) for c in MARKETS}


def check_data(s,bars,rates):
    if not set(MARKETS)<=bars.keys() or not set(COINS)<=rates.keys():
        raise ValueError('missing market')
    first = bars['BTC'][0]['time']
    n = len(bars['BTC'])
    i = (s['next']-first)//BAR
    if first%BAR or i<97 or (i>n and s['next']!=s['start']):
        raise ValueError('stale or insufficient history')
    for coin in MARKETS:
        if len(bars[coin])!=n:
            raise ValueError('unaligned markets')
        if any(type(t)!=int or t%BAR or not isfinite(r) or abs(r)>=1
               for t,r in rates[coin].items()):
            raise ValueError('invalid funding')
        for k,b in enumerate(bars[coin]):
            if (b['time']!=first+k*BAR or
                    not (0<b['low']<=min(b['open'],b['close'])<=max(b['open'],b['close'])<=b['high'])
                    or b['volume']<=0 or not all(isfinite(b[j]) for j in ('high','low','open','close','volume'))):
                raise ValueError('invalid candle')
    if s['tail'] and checkpoint(bars,rates,i)!=s['tail']:
        raise ValueError('archive revision')
    return i,n


def settle(s,bars,rates,i,t,events):
    for coin,p in sorted(s['positions'].items()):
        x = bars[coin][i]['open']
        funding = p['qty']*x*rates[coin].get(t,0.)
        p['funding'] += funding
        s['cash'] -= funding
        if t==p['at']+s['minutes']*60000:
            proceeds = p['qty']*x
            cost = proceeds*FEE+p['entry_fee']
            net = proceeds-p['amount']-cost-p['funding']
            s['cash'] += proceeds*(1-FEE)
            s['net'] += net
            s['cost'] += cost
            s['funding'] += p['funding']
            s['closed'] += 1
            s['stress'] = s['net']-s['cost']
            events.append(dict(action='exit',coin=coin,at=p['at'],entry=p['entry'],
                               exit_time=t,price=x,amount=p['amount'],net=net,
                               stress=net-cost,cost=cost,funding=p['funding']))
            del s['positions'][coin]


def enter(s,bars,i,t,events,excluded):
    mode = s['mode']
    held = s['positions']
    candidates = sorted((-strength(bars[c],i),c) for c in COINS
                        if c not in held and signal(bars[c],i))
    for neg,c in candidates:
        reason = None
        if any(t<gap<=t+s['minutes']*60000 for gap in excluded.get(c,())):
            reason = 'unknown funding'
        elif mode in ('btc','combined') and bars['BTC'][i-1]['close']<.99*bars['BTC'][i-16]['open']:
            reason = 'btc'
        elif mode in ('corr','combined') and any(correlated(bars[c],bars[d],i) for d in held):
            reason = 'corr'
        elif s['cash']<1+FEE:
            reason = 'cash'
        if reason:
            events.append(dict(action='blocked',coin=c,at=t,reason=reason))
            s['blocked'] += 1
            continue
        target = 1000.
        if mode in ('adaptive','combined'):
            target = 500. if -neg<2 else (750. if -neg<3 else 1000.)
        amount = min(target,s['cash']/(1+FEE))
        x = bars[c][i]['open']
        p = dict(at=t,entry=x,qty=amount/x,amount=amount,entry_fee=amount*FEE,funding=0.)
        held[c] = p
        s['cash'] -= amount+p['entry_fee']
        events.append(dict(action='entry',coin=c,volume_multiple=-neg,**p))


def advance(state,bars,rates,excluded=None):
    """Apply confirmed aligned bars once. Return a new state plus entry/exit/block events."""
    validate(state)
    s = deepcopy(state)
    rates = {'BTC':{},**rates}
    start,n = check_data(s,bars,rates)
    events = []
    for i in range(start,n):
        t = bars['BTC'][i]['time']
        settle(s,bars,rates,i,t,events)
        enter(s,bars,i,t,events,excluded or {})
        s['equity'] = s['cash']
        s['equity_cost'] = s['cost']
        for c,p in sorted(s['positions'].items()):
            p['mark'] = bars[c][i]['close']
            value = p['qty']*p['mark']
            s['equity'] += value*(1-FEE)
            s['equity_cost'] += p['entry_fee']+value*FEE
        s['equity_stress'] = s['equity']-s['equity_cost']
        s['peak'] = max(s['peak'],s['equity'])
        s['max_dd'] = max(s['max_dd'],100*(1-s['equity']/s['peak']))
        s['next'] = t+BAR
    if n>start:
        s['tail'] = checkpoint(bars,rates,n)
    validate(s)
    return s,events

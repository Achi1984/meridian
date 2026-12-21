"""Daily paper-only ledger matching V12.126, including its funding proxy.

The caller supplies the decision frozen one UTC day before t, never today's
breakout. Funding covers (t-DAY,t] and uses the prior UTC open for notional.
A position is marked to net liquidation value, including its exit cost.
"""
from copy import deepcopy
from math import isclose, isfinite
from model126 import allow

DAY = 86400000
HOLD = 14 * DAY
COST = .001
COINS = ('ETH','ADA','LINK','BCH','DOT','BNB','DOGE','UNI','AVAX')
VERSIONS = {'switch':'V12.127', 'bull':'V12.128'}
PHASES = ('bull','bear','neutral','unknown')


def initial(variant, start):
    s = dict(version=VERSIONS[variant],variant=variant,role='paper',live=False,
             start=start,observed_until=0,status='warmup',phase='unknown',
             initial=1000.,equity=1000.,equity_stress=1000.,peak=1000.,
             net=0.,cost=0.,funding=0.,max_dd=0.,realized=0.,gross=0.,
             closed=0,pauses=0,halted=False,positions={})
    validate(s)
    return s


def number(x):
    return type(x) in (float,int) and isfinite(x)


def same(x,y):
    return isclose(x,y,abs_tol=1e-8,rel_tol=1e-11)


def reserve(s):
    return sum(p['qty']*p['mark']*COST for p in s['positions'].values())


def validate(s):
    t = s['observed_until']
    held = s['positions']
    if (s['variant'] not in VERSIONS or s['version']!=VERSIONS[s['variant']]
            or s['role']!='paper' or s['live'] is not False or s['initial']!=1000
            or type(s['start'])!=int or s['start']<=0 or s['start']%DAY
            or type(t)!=int or t%DAY or (t and t<s['start'])
            or s['phase'] not in PHASES or type(s['halted'])!=bool
            or s['status'] not in ('warmup','observing','daily','halt')
            or (s['status']=='warmup')!=(t==0)
            or (s['status']=='halt')!=s['halted']
            or not isinstance(held,dict) or len(held)>3
            or (held and s['status']!='observing')
            or any(type(s[k])!=int or s[k]<0 for k in ('closed','pauses'))
            or any(not number(s[k]) for k in ('equity','net','cost','funding','equity_stress',
                                               'peak','max_dd','gross','realized'))
            or s['peak']<max(s['equity'],1000) or s['cost']<0
            or s['max_dd']+1e-8 < 100*(1-s['equity']/s['peak'])
            or (s['max_dd']>=15 and not s['halted'] and s['max_dd']>15+1e-8)
            or (not t and (s['closed'] or s['pauses'] or s['net'] or s['cost']
                           or s['gross'] or s['funding'] or s['max_dd']))):
        raise ValueError('invalid account')
    for coin,p in held.items():
        if (coin not in COINS or type(p['side'])!=int or p['side'] not in (-1,1)
                or (s['variant']=='bull' and p['side']==-1)
                or type(p['at'])!=int or p['at']%DAY or not s['start']<=p['at']<=t<p['at']+HOLD
                or any(not number(p[k]) or p[k]<=0 for k in ('entry','mark','qty'))
                or p['entry']*p['qty']>50+1e-9 or not number(p['funding']) or not number(p['net'])
                or not same(p['net'],p['qty']*(p['side']*(p['mark']-p['entry'])-p['entry']*COST)-p['funding'])):
            raise ValueError('invalid position')
    extra=reserve(s)
    if not (same(s['net'],s['realized']+sum(p['net'] for p in held.values())-extra)
            and same(s['net'],s['gross']-s['cost']-s['funding']-extra)
            and same(s['equity'],1000+s['net'])
            and same(s['equity_stress'],s['equity']-s['cost']-extra)):
        raise ValueError('accounting mismatch')


def advance(state,t,opens,rates,signals,phase):
    validate(state)
    s=deepcopy(state)
    events=[]
    prev=s['observed_until']
    if type(t)!=int or t<=0 or t%DAY:
        raise ValueError('invalid UTC day')
    if t==prev:
        return s,events
    if t!=(prev+DAY if prev else s['start']) or phase not in PHASES:
        raise ValueError('missing or regressive day or phase')
    candidates=list(signals)
    seen=set()
    for rank,c,side in candidates:
        if c not in COINS or c in seen or not number(rank) or rank>=0 or type(side)!=int or side not in (1,-1):
            raise ValueError('invalid signal')
        seen.add(c)
    held=s['positions']
    for c in set(held)|seen:
        if not number(opens.get(c)) or opens[c]<=0:
            raise ValueError('missing open '+c)
    # Before exit reserves, equivalent to study126.simulate's running net.
    net=s['net']+reserve(s)

    def close(c,reason):
        nonlocal net
        p=held.pop(c)
        fee=p['qty']*p['mark']*COST
        net-=fee
        s['cost']+=fee
        s['closed']+=1
        pnl=p['net']-fee
        s['realized']+=pnl
        events.append(dict(action='exit',coin=c,at=t,reason=reason,fee=fee,net=pnl,position=p))

    for c,p in sorted(held.items()):
        rate=rates.get(c)
        if not number(rate) or abs(rate)>=1:
            raise ValueError('missing or invalid funding '+c)
        gross=p['side']*p['qty']*(opens[c]-p['mark'])
        paid=p['side']*p['qty']*p['mark']*rate
        s['gross']+=gross
        s['funding']+=paid
        net+=gross-paid
        p['funding']+=paid
        p['net']+=gross-paid
        p['mark']=opens[c]
        events.append(dict(action='mark',at=t,coin=c,gross=gross,rate=rate,paid=paid,price=p['mark']))
        if t==p['at']+HOLD:
            close(c,'time')

    liquidation=net-reserve(s)
    floor=.85*s['peak']-1000
    day_floor=.97*s['equity']-1000
    s['halted']=s['halted'] or liquidation<=floor
    pause=liquidation<=day_floor
    s['pauses']+=int(pause)
    s['status']='halt' if s['halted'] else 'daily' if pause else 'observing'
    if pause or s['halted']:
        for c in sorted(held):
            close(c,s['status'])
    for rank,c,side in sorted(candidates):
        amount=min(1000.,1000+net)*.05
        fee=amount*COST
        reason=None
        if s['status']!='observing': reason=s['status']
        elif not allow(s['variant'],{'phase':phase},side): reason='phase'
        elif c in held: reason='occupied'
        elif len(held)>=3: reason='capacity'
        elif liquidation-2*fee<=max(floor,day_floor): reason='risk'
        audit=dict(coin=c,side=side,at=t,decision=t-DAY,phase=phase,volume=-rank)
        if reason:
            events.append(dict(action='blocked',reason=reason,**audit))
            continue
        liquidation-=2*fee
        s['cost']+=fee
        net-=fee
        held[c]=dict(at=t,side=side,entry=opens[c],mark=opens[c],qty=amount/opens[c],net=-fee,funding=0.)
        events.append(dict(action='entry',price=opens[c],fee=fee,amount=amount,**audit))

    s['net']=net-reserve(s)
    s['equity']=1000+s['net']
    s['equity_stress']=s['equity']-s['cost']-reserve(s)
    s['peak']=max(s['peak'],s['equity'])
    s['max_dd']=max(s['max_dd'],100*(1-s['equity']/s['peak']))
    s.update(observed_until=t,phase=phase)
    validate(s)
    return s,events

"""Independent 240-minute paper accounts. Only completed 15-minute bars from the public archive."""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite, isclose
from pathlib import Path
from statistics import median
import time

BAR=900000
DAY=96*BAR
VERSIONS={'ALGO':'V12.67','ICP':'V12.68'}
START=int(datetime(2026,12,21,9,30,tzinfo=timezone.utc).timestamp()*1000)
FEE=.0007


def signal(bars,i):
    if i<97:
        raise ValueError('insufficient lookback')
    b=bars[i-1]
    return (b['high']>=1.02*bars[i-4]['open'] and b['close']<b['open'] and
            b['close']<=.995*b['high'] and
            b['volume']>=1.5*median(x['volume'] for x in bars[i-97:i-1]))


def digest(bars):
    return sha256(json.dumps(bars,sort_keys=True,allow_nan=False).encode()).hexdigest()


def fingerprint(bars,rates):
    # Match the exact timestamps included in the rolling 97-bar checkpoint.
    return digest([bars, {b['time']:rates[b['time']] for b in bars if b['time'] in rates}])


def validate(s,coin):
    if (s['minutes']!=240 or s['market']!=coin+'-USDT-SWAP' or s['mode']!='paper' or s['live'] is not False
            or s['version']!=VERSIONS[coin] or s['initial']!=1000 or s['start']!=START
            or type(s['next'])!=int or s['next']<START or s['next']%BAR
            or type(s['closed'])!=int or s['closed']<0
            or not all(isfinite(s[k]) for k in ('cash','equity','net'))):
        raise ValueError('account mismatch')
    p=s['position']
    cash=s['initial']+s['net']
    equity=cash
    if p is not None:
        if not (p['entry']>0 and p['qty']>0 and START<=p['at']<s['next']<=p['at']+16*BAR
                and p['at']%BAR==0 and isclose(p['qty']*p['entry'],min(1000,cash))
                and isclose(p['entry_fee'],p['qty']*p['entry']*FEE)):
            raise ValueError('position mismatch')
        cash-=p['entry_fee']+p['funding']
        equity=cash+p['qty']*(s['mark']*(1-FEE)-p['entry'])
    if not isclose(s['cash'],cash,abs_tol=1e-8) or not isclose(s['equity'],equity,abs_tol=1e-8):
        raise ValueError('ledger mismatch')
    if s['next']>START and not s['tail']:
        raise ValueError('missing tail')


def alternatives(bars,rates,position):
    """Paired exits only. Caller settles the original trade regardless of this output."""
    from study import exit_index
    rows={}
    for mode in ('fixed','protect','momentum','both'):
        k=exit_index(bars,rates,0,16,mode)
        if not 1<=k<=16:
            raise ValueError('exit range')
        x=bars[k]['open']
        qty=position['qty']
        funding=sum(qty*b['open']*rates.get(b['time'],0) for b in bars[1:k+1])
        cost=position['entry_fee']+FEE*qty*x
        net=qty*(x-position['entry'])-cost-funding
        rows[mode]=dict(exit_time=bars[k]['time'],price=x,funding=funding,cost=cost,
                        net=net,stress=net-cost)
    json.dumps(rows,allow_nan=False)
    return rows


def advance(state,bars,rates,hours,coin):
    validate(state,coin)
    s=deepcopy(state)
    first=bars[0]['time']
    end=first+len(bars)*BAR
    if (first%DAY or first>s['next']-97*BAR or hours not in (1,2,4,8)
            or set(rates)!=set(range(first,end,hours*4*BAR))
            or any(not isfinite(x) or abs(x)>=1 for x in rates.values())):
        raise ValueError('coverage')
    for j,b in enumerate(bars):
        if (b['time']!=first+j*BAR or not (0<b['low']<=min(b['open'],b['close'])
                <=max(b['open'],b['close'])<=b['high'] and b['volume']>0)
                or not all(isfinite(b[k]) for k in ('open','close','volume','high','low'))):
            raise ValueError('invalid series')
    i=(s['next']-first)//BAR
    if s['tail'] and (end<s['next'] or fingerprint(bars[i-97:i],rates)!=s['tail']):
        raise ValueError('archive revision or stale data')
    events=[]
    for j in range(i,len(bars)):
        b=bars[j]
        t,x=b['time'],b['open']
        p=s['position']
        if p:
            funding=p['qty']*x*rates.get(t,0)
            s['cash']-=funding
            p['funding']+=funding
            if t==p['at']+16*BAR:
                gross=p['qty']*(x-p['entry'])
                fee=p['qty']*x*FEE
                net=gross-fee-p['entry_fee']-p['funding']
                s['cash']+=gross-fee
                s['net']+=net
                s['closed']+=1
                error=None
                try:
                    shadow=alternatives(deepcopy(bars[j-16:j+1]),rates.copy(),p.copy())
                    if not isclose(shadow['fixed']['net'],net,abs_tol=1e-8):
                        raise ValueError('reference mismatch')
                except Exception as exc:
                    shadow=None
                    error=type(exc).__name__
                events.append(dict(**p,alternatives=shadow,research_error=error,action='exit',exit_time=t,price=x,
                                   gross=gross,exit_fee=fee,net=net))
                s['position']=None
        if not s['position'] and s['cash']>0 and signal(bars,j):
            amount=min(1000,s['cash'])
            p=dict(at=t,entry=x,qty=amount/x,entry_fee=amount*FEE,funding=0.)
            s['cash']-=p['entry_fee']
            s['position']=p
            events.append(dict(action='entry',**p))
        p=s['position']
        s['mark']=b['close']
        s['equity']=s['cash']+(p['qty']*(s['mark']*(1-FEE)-p['entry']) if p else 0)
        s['next']=t+BAR
    if end>START:
        s['tail']=fingerprint(bars[-97:],rates)
    validate(s,coin)
    return s,events


def main():
    from transfer import _load
    import sys
    coin=sys.argv[1]
    old=json.loads(Path('ledger/state.json').read_text())
    validate(old,coin)
    first=(old['next']-97*BAR)//DAY*DAY
    end=(int(time.time()*1000)-90000)//BAR*BAR
    if end<first+DAY or end-first>58*DAY:
        raise ValueError('invalid recovery window')
    bars,rates,tick,hours=_load(old['market'],first,end)
    if bars[0]['time']!=first or bars[-1]['time']+BAR!=end:
        raise ValueError('incorrect bounds')
    state,events=advance(old,bars,rates,hours,coin)
    state['observed_until']=end
    state['status']='warmup' if end<=START else 'observing'
    out=Path('result')
    out.mkdir(exist_ok=True)
    (out/'state.json').write_text(json.dumps(state,indent=2,sort_keys=True,allow_nan=False)+'\n')
    (out/'events.json').write_text(json.dumps(events,allow_nan=False)+'\n')
    print(coin+'_240_PAPER',json.dumps(state,allow_nan=False))


if __name__=='__main__':
    main()

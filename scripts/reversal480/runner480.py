"""Independent 480-minute paper accounts. Only completed 15-minute bars from the public archive."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from math import isfinite, isclose
from pathlib import Path
import time

from paper import BAR, DAY, FEE, fingerprint, signal

VERSIONS={'ENA':'V12.85','LTC':'V12.86','ICP':'V12.87','ETC':'V12.87'}
START=int(datetime(2026,12,21,12,30,tzinfo=timezone.utc).timestamp()*1000)


def validate(s,coin):
    if (s['role'] != ('paper' if coin in ('ENA','LTC') else 'forward')
            or s['minutes']!=480 or s['market']!=coin+'-USDT-SWAP' or s['mode']!='paper' or s['live'] is not False
            or s['version']!=VERSIONS[coin] or s['initial']!=1000 or s['start']!=START
            or type(s['next'])!=int or s['next']<START or s['next']%BAR
            or type(s['closed'])!=int or s['closed']<0
            or not all(isfinite(s[k]) for k in ('cash','equity','net'))):
        raise ValueError('account mismatch')
    p=s['position']
    cash=s['initial']+s['net']
    equity=cash
    if p is not None:
        if not (type(p['at'])==int and isfinite(p['funding']) and p['entry']>0 and p['qty']>0 and START<=p['at']<s['next']<=p['at']+32*BAR
                and p['at']%BAR==0 and isclose(p['qty']*p['entry'],min(1000,cash))
                and isclose(p['entry_fee'],p['qty']*p['entry']*FEE)):
            raise ValueError('position mismatch')
        cash-=p['entry_fee']+p['funding']
        equity=cash+p['qty']*(s['mark']*(1-FEE)-p['entry'])
    if not isclose(s['cash'],cash,abs_tol=1e-8) or not isclose(s['equity'],equity,abs_tol=1e-8):
        raise ValueError('ledger mismatch')
    if s['next']>START and not s['tail']:
        raise ValueError('missing tail')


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
            if t==p['at']+32*BAR:
                gross=p['qty']*(x-p['entry'])
                fee=p['qty']*x*FEE
                net=gross-fee-p['entry_fee']-p['funding']
                s['cash']+=gross-fee
                s['net']+=net
                s['closed']+=1
                s.setdefault('pending',[]).append(dict(at=p['at'],amount=p['qty']*p['entry'],net=net))
                events.append(dict(**p,action='exit',exit_time=t,price=x,
                                   gross=gross,exit_fee=fee,net=net,stress=net-fee-p['entry_fee']))
                s['position']=None
        if not s['position'] and s['cash']>0 and signal(bars,j):
            amount=min(1000,s['cash'])
            p=dict(at=t,entry=x,qty=amount/x,entry_fee=amount*FEE,funding=0.)
            s['cash']-=p['entry_fee']
            s['position']=p
            events.append(dict(action='entry',**p))
        p=s['position']
        while s.get('pending') and s['pending'][0]['at']+96*BAR <= t:
            ref=s['pending'].pop(0)
            event=dict(action='comparison',at=ref['at'],through=t,amount=ref['amount'])
            try:
                if ref['at']+96*BAR != t:
                    raise ValueError('stale comparison')
                event['paired']=comparison(bars,rates,j-96,ref)
            except Exception as exc:
                event.update(paired=None,research_error=type(exc).__name__)
            events.append(event)
        s['mark']=b['close']
        s['equity']=s['cash']+(p['qty']*(s['mark']*(1-FEE)-p['entry']) if p else 0)
        s['next']=t+BAR
    if end>START:
        s['tail']=fingerprint(bars[-97:],rates)
    validate(s,coin)
    return s,events


def comparison(bars,rates,i,ref):
    from research90 import paired
    rows={}
    for rule,data in paired(bars,rates,i):
        for k in ('net','stress','funding','cost'):
            data[k]*=ref['amount']/1000
        rows[str(rule)]=data
    if not isclose(rows['480']['net'],ref['net'],abs_tol=1e-8):
        raise ValueError('comparison reference')
    json.dumps(rows,allow_nan=False)
    return rows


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
    print(coin+'_480_'+state['role'],json.dumps(state,allow_nan=False))


if __name__=='__main__':
    main()

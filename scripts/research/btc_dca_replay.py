"""Frozen offline comparison of single entry, pullback add and winner add."""
from collections import Counter
import hashlib
import json
from math import fsum, isfinite
from pathlib import Path
import sys

from btc_compound_paper import FEE, HOUR, SLIP, setup, trail
from btc_regime_hybrid import DAY, regime

ARMS = ('single', 'pullback', 'winner')
CAP = 500.
RISK = 5.
START = 1704067200000
SPLIT = 1735689600000
END = 1767225600000
TOL = 1e-8


def close_value(lot, raw, side, fee, slip):
    if lot is None:
        return 0.
    exit_fill = raw*(1-side*slip)
    return lot['qty']*(side*(exit_fill-lot['entry'])-fee*(exit_fill+lot['entry']))+lot['funding']


def new_lot(raw, stop, side, budget, notional, fee, slip):
    entry = raw*(1+side*slip)
    stop_fill = stop*(1-side*slip)
    risk_one = side*(entry-stop_fill)+fee*(entry+stop_fill)
    if side*(raw-stop) <= 0 or risk_one <= 0 or notional <= 0:
        return None
    qty = min(budget/risk_one, notional/entry)
    return dict(entry=entry, qty=qty, funding=0.)


def eligible(t, bars, episode, name):
    """The candidate at the boundary uses only completed candles."""
    o, _, _, close = bars[t-HOUR]
    side, raw, stop = (episode[k] for k in ('side','entryOpen','initialStop'))
    if name == 'pullback':
        return side*(close-raw)<0 and side*(close-o)>0
    return side*(close-raw) >= abs(raw-stop)


def features(t, bars, side):
    close = bars[t-HOUR][3]
    inputs = {f'signedReturn{n}h':side*(close/bars[t-(n+1)*HOUR][3]-1) for n in (1,6,24)}
    window = [bars[t-n*HOUR] for n in range(1,25)]
    inputs['range24h'] = (max(b[1] for b in window)-min(b[2] for b in window))/close
    return inputs


def start_episode(t, raw, stop, side, fee, slip):
    arms = {}
    for name in ARMS:
        lot = new_lot(raw, stop, side, RISK if name=='single' else RISK/2, CAP, fee, slip)
        arms[name] = dict(starter=lot, addLot=None, starterNotional=lot['entry']*lot['qty'],
                          addNotional=0., add=None, request=None, marks=[])
    return dict(entryAt=t, entryOpen=raw, initialStop=stop, activeStop=stop, side=side,
                arms=arms, exitAt=None, exitReason=None)


def request_add(arm, episode, name, t, bars, fee, slip, exit_at_open):
    if arm['request'] or not eligible(t, bars, episode, name):
        return
    side, raw, initial = episode['side'], bars[t][0], episode['initialStop']
    starter = arm['starter']
    request = arm['request'] = dict(at=t, status='refused')
    if exit_at_open:
        request['reason'] = exit_at_open
        return
    signed_move = side*(raw-episode['entryOpen'])
    if (name=='pullback' and signed_move>=0) or (name=='winner' and signed_move<abs(episode['entryOpen']-initial)):
        request['reason'] = 'openPriceNoLongerEligible'
        return
    room = CAP - starter['qty']*raw
    lot = new_lot(raw,initial,side,RISK/2,room,fee,slip)
    if lot is None:
        request['reason'] = 'noNotionalOrStopRoom'
        return
    risk = -close_value(starter,initial,side,fee,slip)-close_value(lot,initial,side,fee,slip)
    if risk > RISK+TOL:
        request.update(reason='combinedStopRisk', proposedStopRisk=risk)
        return
    arm['addLot'] = lot
    arm['addNotional'] = lot['qty']*lot['entry']
    arm['add'] = dict(at=t,decisionAt=t,features=features(t,bars,side), plannedStopRisk=risk,
                      starterMarketNotional=starter['qty']*raw,
                      starterMarkedNet=close_value(starter,raw,side,fee,slip))
    request.update(status='filled',reason='eligible')


def mark(episode, t, raw, fee, slip):
    for arm in episode['arms'].values():
        starter, add = (close_value(arm[k],raw,episode['side'],fee,slip) for k in ('starter','addLot'))
        arm.update(starterNet=starter,addNet=add,totalNet=starter+add)
        arm['marks'].append([t,starter,add])


def check_source(bars,rates,start,end):
    for t in range(start-30*DAY,end,HOUR):
        if t not in bars:
            raise ValueError(f'missing hourly candle at {t}')
        o,h,l,c = bars[t]
        if not all(map(isfinite,(o,h,l,c))) or not 0<l<=min(o,c)<=max(o,c)<=h:
            raise ValueError(f'invalid hourly candle at {t}')
    for t in range(start,end,HOUR):
        if t%(8*HOUR)==0 and t not in rates:
            raise ValueError(f'missing funding receipt at {t}')
        if not isfinite(rates.get(t,0.)):
            raise ValueError('invalid funding rate')


def replay(bars,rates,start,end,fee=FEE,slip=SLIP,*,entry_filter=None):
    check_source(bars,rates,start,end)
    episodes, p = [], None
    for t in range(start,end,HOUR):
        o,h,l,c = bars[t]
        direction = regime(bars,t)['direction']
        reason = None
        if p:
            side, active = p['side'],p['activeStop']
            for arm in p['arms'].values():
                for key in ('starter','addLot'):
                    lot = arm[key]
                    if lot is not None:
                        lot['funding'] -= side*lot['qty']*o*rates.get(t,0.)
            if side!=direction:
                reason = 'regimeAtOpen'
            elif side*(o-active)<=0:
                reason = 'gapStop'
            for name in ('pullback','winner'):
                request_add(p['arms'][name],p,name,t,bars,fee,slip,reason)
        else:
            if not direction:
                continue
            stop,_ = setup(bars,t,direction)
            if stop is None or direction*(o-stop)<=0:
                continue
            if entry_filter is not None and not entry_filter(bars[t-HOUR],direction):
                continue
            p = start_episode(t,o,stop,direction,fee,slip)
            episodes.append(p)
        side, active = p['side'], p['activeStop']
        if reason:
            raw = o
        elif (l<=active if side==1 else h>=active):
            reason,raw = 'stop',active
        else:
            raw = c
        mark(p,t,raw,fee,slip)
        if reason:
            p.update(exitAt=t,exitReason=reason)
            p = None
        else:
            level = trail(bars,t,side)
            p['activeStop'] = max(active,level) if side==1 else min(active,level)
    return dict(episodes=episodes,summary={name:summarize(episodes,name) for name in ARMS},
                start=start,endExclusive=end,hours=(end-start)//HOUR,dataGaps=0)


def summarize(episodes,name):
    balance = peak = 1000.
    max_dd = marked = 0.
    requests, closed, overruns = Counter(), [], []
    for p in episodes:
        a = p['arms'][name]
        if a['request']:
            requests[a['request']['reason']] += 1
        for _,starter,add in a['marks']:
            equity = balance+starter+add
            peak = max(peak,equity)
            max_dd = max(max_dd,1-equity/peak)
            if min(balance,equity)<CAP:
                raise ValueError('fixed exposure cap exceeds funded equity')
        if p['exitAt'] is None:
            marked = a['totalNet']
        else:
            total = a['totalNet']
            closed.append(total)
            balance += total
            if total < -RISK-TOL:
                overruns.append(dict(at=p['entryAt'],net=total))
    winners = sorted((x for x in closed if x>0),reverse=True)[:2]
    return dict(closed=len(closed), open=sum(p['exitAt'] is None for p in episodes),
                realized=fsum(closed),openNet=marked,totalNet=balance-1000+marked,
                maxDrawdown=max_dd,starterNet=fsum(p['arms'][name]['starterNet'] for p in episodes),
                addNet=fsum(p['arms'][name]['addNet'] for p in episodes),
                eligibleAdds=sum(requests.values()), filledAdds=requests['eligible'],
                addDecisions=dict(requests), stopBudgetOverruns=overruns,
                removedTopWinners=winners,realizedExcludingTwoBest=fsum(closed)-sum(winners))


def main(source,output):
    raw = Path(source).read_bytes()
    data = json.loads(raw)
    bars = {t:tuple(bar) for t,*bar in data['candles']}
    rates = dict(data['funding'])
    if data['instrument']!='BTC-USDT-SWAP' or len(bars)!=len(data['candles']) or len(rates)!=len(data['funding']):
        raise ValueError('unexpected instrument or duplicate observations')
    scenarios = {}
    for name,mult in [('normal',1),('doubleCosts',2)]:
        scenarios[name] = {year:replay(bars,rates,a,b,FEE*mult,SLIP*mult)
                           for year,a,b in [('2024',START,SPLIT),('2025',SPLIT,END)]}
    result = dict(evidence=dict(inputSHA256=hashlib.sha256(raw).hexdigest(),
                                fundingVerified=True,fundingEvents=len(rates),candles=len(bars),
                                feePerSide=FEE,slipPerSide=SLIP), scenarios=scenarios)
    Path(output).write_text(json.dumps(result,allow_nan=False,separators=(',',':'))+'\n')
    for scenario,periods in scenarios.items():
        for year,period in periods.items():
            print(scenario,year,{arm:round(s['totalNet'],3) for arm,s in period['summary'].items()})


if __name__ == '__main__':
    main(*sys.argv[1:])

"""Forward-only simulated OKX book entries. No exchange operations.

The caller supplies complete prevalidated funding and OHLC history. The first
minute overlapping the observed entry may overstate adverse excursions by
<60s. Never apply that minute's opening gap. Stop timestamps are interval
bounds, not claims about intrabar execution. Mark at completed 15m closes,
except at entry where the immediate opposite quote includes the spread.
"""
from copy import deepcopy
from math import fsum,isfinite
from statistics import median

BAR=900000
MIN=60000
COINS=('BTC','ETH','SOL')
ALLOC=1000./len(COINS)
COST=.0008


def check(ok):
    if not ok:
        raise ValueError('inconsistent Volume-OI paper inputs')


def init(now_ms):
    check(type(now_ms) is int and now_ms>0)
    return dict(version='V12.176',initial=1000.,created=now_ms,journal=[],
                markets={c:dict(last=0,position=None,signals=0,blocked=0,skipped=0,
                                note='Start') for c in COINS})


def _validate(bars,start,end,step):
    check([b['time'] for b in bars]==list(range(start,end,step)))
    for b in bars:
        o,h,l,c=(b[k] for k in ('open','high','low','close'))
        check(0<l<=min(o,c)<=max(o,c)<=h and isfinite(h) and isfinite(o) and isfinite(c))


def _side(bars):
    b=bars[-1]
    check(all(isfinite(r['volume']) and r['volume']>0 for r in bars[-97:]))
    if b['volume']<2*median(r['volume'] for r in bars[-97:-1]):
        return 0
    if b['close']>max(r['high'] for r in bars[-25:-1]):
        return 1
    return -1 if b['close']<min(r['low'] for r in bars[-25:-1]) else 0


def _mark(p,price,when):
    gross=p['side']*p['qty']*(price-p['entry'])
    cost=p['qty']*(p['entry']+price)*COST
    p.update(gross=gross,cost=cost,net=gross+p['funding']-cost,price=price,marked=when)


def _stop(p,bar):
    stop=p['stop']
    # The opening price of the first observed minute predates the entry.
    o=bar['open'] if bar['time']>p['at'] else stop
    if p['side']==1 and bar['low']<=stop:
        return min(stop,o)
    if p['side']==-1 and bar['high']>=stop:
        return max(stop,o)
    return None


def _advance(out,m,bars,rates,minutes):
    p=m['position']
    check(bars[0]['time']<=m['last'] and p['signal']<=m['last']<p['signal']+16*BAR)
    for b in bars:
        t=b['time']
        if t<m['last']:
            continue
        if t==p['signal']:
            first=p['at']//MIN*MIN
            check(t<=first<t+BAR and minutes is not None)
            group=[a for a in minutes if first<=a['time']<t+BAR]
            _validate(group,first,t+BAR,MIN)
            width=MIN
        else:
            p['funding']-=p['side']*p['qty']*b['open']*rates.get(t,0.)
            group=[b]
            width=BAR
        for row in group:
            price=_stop(p,row)
            if price is not None:
                _mark(p,price,row['time']+width)
                p.update(reason='stop',exit_bar=row['time'],exit_width=width)
                break
        else:
            _mark(p,b['close'],t+BAR)
            if t+BAR<p['signal']+16*BAR:
                continue
            p.update(reason='time',exit_bar=t,exit_width=BAR)
        out['journal'].append(p)
        m['position']=None
        return


def _fresh(snapshot,coin,end,now):
    if not snapshot or snapshot.get('status')!='ok' or snapshot.get('symbol')!=coin+'-USDT-SWAP':
        return False
    observed=snapshot['observed']
    return (end<=observed<=now and now-observed<=MIN and
            end<=snapshot['book_ts']<=observed+1000 and observed-snapshot['book_ts']<=15000
            and 0<snapshot['bid']<snapshot['ask'] and isfinite(snapshot['ask'])
            and snapshot['bid']>.985*snapshot['ask'] and snapshot['ask']<1.015*snapshot['bid'])


def step(state,coin,bars,rates,snapshot,confirm,now_ms,entry_minutes=None,cascade_side=None):
    """Advance exactly one market. Missing history aborts without mutating state.

    Cascade mode must pass 0 explicitly when there is no cascade. Unseen older
    intervals only process exits. Each latest signal is consumed at most once.
    """
    check(coin in COINS and state['initial']==1000. and now_ms>=state['created'])
    check(len(bars)>=97 and bars[0]['time']%BAR==0)
    end=bars[-1]['time']+BAR
    _validate(bars,bars[0]['time'],end,BAR)
    check(all(type(t) is int and t%BAR==0 and isfinite(r) and abs(r)<1 for t,r in rates.items()))
    check(cascade_side is None or type(cascade_side) is int and cascade_side in (-1,0,1))
    out=deepcopy(state)
    m=out['markets'][coin]
    check(m['last']<=end<=now_ms)
    if m['last']==end:
        return out
    if m['position']:
        _advance(out,m,bars,rates,entry_minutes)
    previous=max(m['last'],((state['created']+BAR-1)//BAR)*BAR)
    m['skipped']+=max(0,(end-previous)//BAR-1)
    m['last']=end
    m['note']='Kein Signal'
    if m['position']:
        m['note']='Offen'
    elif end-BAR<state['created']:
        m['note']='Startphase'
    elif now_ms-end>10*MIN:
        m['skipped']+=1
        m['note']='Verspätet'
    else:
        if cascade_side is None and not all(isfinite(b['volume']) and b['volume']>0 for b in bars[-97:]):
            m['note']='Volumen fehlt, Einstieg gesperrt'
            return out
        side=_side(bars) if cascade_side is None else cascade_side
        if side:
            m['signals']+=1
            equity=ALLOC+fsum(x['net'] for x in out['journal'] if x['coin']==coin)
            if equity<=0 or not _fresh(snapshot,coin,end,now_ms) or confirm.get(side) is not True:
                m['blocked']+=1
                m['note']='Gesperrt'
            else:
                price=snapshot['ask'] if side==1 else snapshot['bid']
                p=dict(coin=coin,side=side,signal=end,at=snapshot['observed'],entry=price,
                       qty=min(ALLOC*.25,equity)/price,stop=price*(1-side*.015),funding=0.,
                       source='volume' if cascade_side is None else 'cascade',book=deepcopy(snapshot))
                _mark(p,snapshot['bid'] if side==1 else snapshot['ask'],p['at'])
                m['position']=p
                m['note']='Einstieg'
    return out


def totals(state):
    opened=[m['position'] for m in state['markets'].values() if m['position']]
    rows=state['journal']+opened
    net=fsum(x['net'] for x in rows)
    costs=fsum(x['cost'] for x in rows)
    return dict(net=net,stress=net-costs,funding=fsum(x['funding'] for x in rows),
                costs=costs,closed=len(state['journal']),open=len(opened),
                realized=fsum(x['net'] for x in state['journal']),equity=state['initial']+net)

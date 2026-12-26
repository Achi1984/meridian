"""M19.90–95. All values are paper values in USDT. No mutable trading state."""
from collections import Counter
import math
from capture import M,Q,LOCK,NAMES,guard
START=1798315200000
FEE=.0007
HORIZONS=(240,300,360,420,480)

def cost(p,books):
    q=p['qty']
    if not (0<q<math.inf and 0<p['ask']<math.inf and 0<p['bid']<math.inf):raise ValueError('fill')
    if not (p['signal']+5*M<=p['entry']<p['signal']+6*M and p['entry']<p['exit']<LOCK):
        raise ValueError('fill time')
    events=p['events']
    if len(set(e[0] for e in events))!=len(events) or any(not p['entry']<ts<=p['exit'] for ts,_,_ in events):
        raise ValueError('event time')
    fees=q*(p['ask']+p['bid'])*FEE
    funding=-q*sum(mark*rate for ts,mark,rate in events)
    net=q*(p['bid']-p['ask'])-fees+funding
    for key,v in [('fees',fees),('funding',funding),('net',net)]:
        if not math.isclose(p[key],v,rel_tol=0,abs_tol=1e-7):raise ValueError(key)
    out=dict(signal=p['signal'],fees=fees,funding=funding,net=net,
             entry_delay_ms=p['entry']-p['signal']-5*M,exit_delay_ms=p['exit']-p['signal']-p['due']*M)
    for side,key,sign in [('entry','ask',1),('exit','bid',-1)]:
        b=books.get(p[side])
        known=b and b['last']==p[side] and 0<=p[side]-b['quote']<=10000
        out[side]=None if not known else dict(depth_usdt=sign*(p[key]-b[key])*q,
            depth_bp=sign*(p[key]/b[key]-1)*10000,half_spread_usdt=q*(b['ask']-b['bid'])/2,
            quote_age_ms=p[side]-b['quote'])
    return out

def mark(p,b):
    # Top of book only. Neither executable depth nor pending funding is inferred.
    return p['qty']*(b['bid']-p['ask']-FEE*(p['ask']+b['bid']))

def report(st,history,now):
    guard(now)
    if not START<=now<LOCK or st['last']>now or st['schema']!='ALGO-199.1':raise ValueError('state')
    slots={}
    for row in history:
        t=int(row['slot'])
        if t in slots or t%Q or t<START or t+7*M>now:raise ValueError('observation time')
        slots[t]=row
    gaps=[t for t in range(START,now-12*M+1,Q) if t not in slots]
    statuses=Counter(r['status'] for r in history)
    books={}
    for t,r in slots.items():
        b=r['sample']
        if 'bid' not in b:continue
        if not (t<=b['last']<t+Q and b['last']<=now and 0<=b['last']-b['quote']<=10000
                and 0<b['bid']<b['ask']<math.inf):raise ValueError('market')
        books[b['last']]=b
    byslot={ts//Q*Q:b for ts,b in books.items()}
    signals=st['signals']
    if len({s['t'] for s in signals})!=len(signals) or any(not s['t']<=s['at']<=st['last'] for s in signals):
        raise ValueError('signals')
    accounts={};closed={};positions={}
    for n in NAMES:
        a=st['accounts'][n]
        trades=a['trades']
        if any(p['exit']>st['last'] for p in trades):raise ValueError('future exit')
        results=[cost(p,books) for p in trades]
        closed[n]={x['signal']:x['net'] for x in results}
        if len(closed[n])!=len(trades) or not math.isclose(a['cash'],1000+sum(closed[n].values()),abs_tol=1e-7,rel_tol=0):
            raise ValueError('ledger')
        opened=a['position']
        positions[n]={p['signal']:p for p in trades+([opened] if opened else [])}
        outcomes=Counter(s[n] for s in signals)
        if set(positions[n])!={s['t'] for s in signals if s[n]=='filled'}:raise ValueError('signals vs fills')
        curve=[]
        if opened:
            if not opened['signal']+5*M<=opened['entry']<opened['signal']+6*M or opened['entry']>st['last']:
                raise ValueError('open time')
            curve=[(ts,mark(opened,b)) for ts,b in sorted(books.items()) if opened['entry']<=ts<=st['last']]
        accounts[n]=dict(outcomes=dict(outcomes),not_filled=sum(outcomes.values())-outcomes['filled'],
            cash=a['cash'],open=bool(opened),marks=len(curve),last_mark=curve[-1] if curve else None,
            best_mark=max((v for _,v in curve),default=None),worst_mark=min((v for _,v in curve),default=None),
            costs=results,fees=sum(x['fees'] for x in results),funding=sum(x['funding'] for x in results))
    common=set.intersection(*(set(m) for m in closed.values()))
    scores={n:sum(closed[n][t] for t in common) for n in NAMES}
    for n,a in accounts.items():
        a.update(paired_net=scores[n] if common else None,
                 rank=1+sum(x>scores[n]+1e-8 for x in scores.values()) if common else None)
    pairs=[]
    for t in sorted(set.intersection(*(set(m) for m in positions.values()))):
        p=positions['Control'][t]
        bs=[byslot.get(t+k*M) for k in HORIZONS]
        if all(b and b['last']<t+(k+6)*M and not b['errors'] for b,k in zip(bs,HORIZONS)):
            pairs.append(dict(signal=t,marks=[mark(p,b) for b in bs],at=[b['last'] for b in bs]))
    return dict(observed=dict(statuses),missing_observer=gaps,
        stale_writer=now-st['last']>20*M,accounts=accounts,paired=len(common),
        horizons_minutes=HORIZONS,paired_bid_marks=pairs)

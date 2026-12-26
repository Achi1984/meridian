"""Frozen exit replay. Run python exits140.py /tmp with the M19.135 caches."""
import csv
import json
import math
import sys
from pathlib import Path
from collections import defaultdict
from history import guard, value, M
from portfolio120 import write
from switch130 import inputs, PERIODS, simulate
from weeks import summarize, top5, weekly

TIMES = (15,30,60,120)
RULES = ('base', *TIMES, 'protect', 'half')
MODES = ('adaptive','recovery','equal_recovery')


def plan(rule,t,b,confirmed,weak):
    if rule == 'base':
        return None
    if rule in TIMES:
        return None if confirmed[t,rule] else rule
    if rule == 'protect':
        return next((k for k in (60,120,180)
                     if weak[t,k] is True and b[k-1]['close'] > b[5]['open']),None)
    if rule == 'half':
        return 120 if confirmed[t,120] and b[119]['close'] > b[5]['open'] else None
    raise ValueError('rule')


def fill(t,k,b,grid):
    guard(t+(k+6)*M)
    start = 5 if t+k*M in grid else 1
    for j in range(k+start,k+7):
        if b[j]['volume']>0:
            return j
    raise ValueError('no traded minute')


def paths(root,longs):
    from signals140 import confirmations
    from protect140 import protections
    guard()
    confirmed,weak = confirmations(root,longs),protections(root,longs)
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    grid={int(r['signal']) for r in csv.DictReader((root/'m198out/signals.csv').read_text(encoding='utf-8-sig').splitlines())}
    result,detail={},[]
    for entry,end,r7,r14,x,recovery in longs:
        t=entry-5*M
        guard(t+720*M)
        b=json.loads((root/f'm195/paths/{t}.json').read_bytes())
        row=dict(signal=t,recovery=recovery,adaptive_end=end,net14_unit=r14)
        row.update({f'both{k}':confirmed[t,k] for k in TIMES})
        row.update({f'weak{k}':weak[t,k] for k in (60,120,180)})
        for rule in RULES:
            k=plan(rule,t,b,confirmed,weak)
            if k is None:
                continue
            j=fill(t,k,b,grid)
            if not entry<t+j*M<end:
                raise ValueError('exit bounds')
            row[f'exit_{rule}']=t+j*M
            for bp in (7,14):
                result[entry,rule,bp]=(t+j*M,value(t,b,rates,5,j,x,bp)/x)
        detail.append({**{f'exit_{r}':None for r in RULES[1:]},**row})
    return result,detail


def replay(left,right,changes,bp,mode,rule):
    guard()
    events=defaultdict(list)
    for side,rows in [('long',left),('short',right if mode=='equal_recovery' else [])]:
        for row in rows:
            t,end=row[:2]
            guard(end)
            if side=='long' and mode!='adaptive' and not row[5]:
                continue
            events[t].append((side,row))
            events[end]
            if side=='long' and (t,rule,bp) in changes:
                events[changes[t,rule,bp][0]]
    fee=bp/10000
    weight=.5 if mode=='equal_recovery' else 1.
    held,closing,orders,trades={},defaultdict(list),{},[]
    cash=1000.
    for ts in sorted(events):
        for side,amount,pnl,last in sorted(closing[ts]):
            cash+=pnl
            trades.append((ts,pnl))
            if last:
                del held[side]
            else:
                held[side]-=amount*(1+fee)
        for side,row in sorted(events[ts]):
            if side in held:
                continue
            cap=min(1000.,cash)
            used=math.fsum(held.values())
            amount=max(0.,min(cap*weight,cap-used))/(1+fee)
            if side=='long':
                lots=math.floor(amount/row[4]/10)
                amount=lots*10*row[4]
            if amount<=1e-9:
                continue
            held[side]=amount*(1+fee)
            if math.fsum(held.values())>cap+1e-7:
                raise ValueError('budget')
            parts=[]
            if side=='long' and (ts,rule,bp) in changes:
                early,ret=changes[ts,rule,bp]
                sold=lots//2*10*row[4] if rule=='half' else amount
                if sold:
                    parts.append((early,sold,sold*ret))
                    amount-=sold
            if amount>0:
                parts.append((row[1],amount,amount*row[2 if bp==7 else 3]))
            for i,(end,size,pnl) in enumerate(parts):
                closing[end].append((side,size,pnl,i==len(parts)-1))
            orders[side,ts]=parts
    if held:
        raise ValueError('open position')
    return trades,orders


def run(root):
    longs,shorts,phase=inputs(root)
    changes,detail=paths(root,longs)
    scores,diagnosis=[],[]
    for period,start,stop in PERIODS:
        left,right=([r for r in rows if start<=r[0]<stop] for rows in (longs,shorts))
        for bp in (7,14):
            for mode in MODES:
                original,audit=simulate(left,right,phase,bp,mode)
                omit=top5(weekly(original))
                base=summarize(original,omit)
                prior={(a['side'],a['entry']) for a in audit}
                if period=='2024-26' and bp==14:
                    for k in TIMES:
                        for phase_name in ('all','bear','bull','sideways'):
                            group=[a for a in audit if a['side']=='long' and phase_name in ('all',a['phase'])]
                            for win in (True,False):
                                rows=[a for a in group if (a['pnl']>0)==win]
                                diagnosis.append(dict(mode=mode,phase=phase_name,k=k,win=win,n=len(rows),
                                    both=sum((a['entry'],k,bp) not in changes for a in rows)))
                for rule in RULES:
                    trades,orders=replay(left,right,changes,bp,mode,rule)
                    if rule=='base' and (trades!=original or prior!=orders.keys()):
                        raise ValueError('baseline drift')
                    s=summarize(trades,omit)
                    passed=(s['own'] is not None and base['own'] is not None and
                        s['own']>max(0,base['own']) and s['common']>0 and s['total']>0 and
                        s['total']>=.9*base['total'] and s['dd_pct']<=base['dd_pct'])
                    scores.append(dict(period=period,bp=bp,mode=mode,rule=rule,n=len(orders),
                        promoted=len(orders.keys()-prior),displaced=len(prior-orders.keys()),
                        changed=sum(side=='long' and (ts,rule,bp) in changes for side,ts in orders),
                        net=s['total'],dd_pct=s['dd_pct'],ex5=s['own'],ex_base5=s['common'],passed=passed))
    write('signals140.csv',detail)
    write('confirmation140.csv',diagnosis)
    write('scores140.csv',scores)


if __name__=='__main__':
    run(Path(sys.argv[1]))

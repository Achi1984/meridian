"""M19.129/130. Offline allocation at entry only, by the prior UTC close."""
from collections import defaultdict
import math
from pathlib import Path
import sys
import filters125
import short125
from history import guard,M
from portfolio120 import START,END,DAY,RESET,write
from weeks import prepare,weekly,top5,summarize

BEGIN = START+28*DAY
JAN25 = 1735689600000
PERIODS = [('2024-26',BEGIN,END),('2024-25',BEGIN,RESET),
           ('2024',BEGIN,JAN25),('2025',JAN25,RESET),('2026',RESET,END)]
MODES = ('adaptive','recovery','equal','equal_recovery','switch','dynamic')


def target(mode,phase,side,recovery):
    if phase not in ('bear','bull','sideways') or mode not in MODES:
        raise ValueError('unknown phase or mode')
    if mode=='switch':
        if side=='short':
            return float(phase=='bear')
        return float(phase=='bull' or (phase=='sideways' and recovery))
    if mode=='dynamic':
        if side=='long' and phase!='bull' and not recovery:
            return 0.
        weight = {'bull':.75,'bear':.25,'sideways':.5}[phase]
        return weight if side=='long' else 1-weight
    if mode in ('adaptive','recovery') and side=='short':
        return 0.
    if mode in ('recovery','equal_recovery') and side=='long' and not recovery:
        return 0.
    return .5 if mode.startswith('equal') else 1.


def simulate(longs,shorts,phases,bp,mode):
    guard()
    if bp not in (7,14) or mode not in MODES:
        raise ValueError('configuration')
    events = defaultdict(list)
    for side,rows in [('long',longs),('short',shorts)]:
        seen=set()
        for row in rows:
            t,end,r7,r14 = row[:4]
            guard(end)
            if (t in seen or not 0<=t<end or not all(math.isfinite(x) for x in (r7,r14))
                or (side=='long' and not 0<row[4]<math.inf)):
                raise ValueError('trade grid')
            seen.add(t)
            events[t].append((side,row))
            events[end]
    trades,audit,held = [],[],{}
    cash=1000.
    fee=bp/10000
    for t in sorted(events):
        for side in sorted(list(held)):
            end,amount,pnl = held[side]
            if end==t:
                cash+=pnl
                trades.append((t,pnl))
                del held[side]
        for side,row in sorted(events[t]):
            phase=phases[t//DAY*DAY]
            fraction=target(mode,phase,side,row[5] if side=='long' else False)
            if not fraction or side in held or (mode=='switch' and held):
                continue
            cap=min(cash,1000.)
            if cap<=0:
                raise ValueError('insolvent')
            used=math.fsum(pos[1] for pos in held.values())
            amount=max(0.,min(cap*fraction,cap-used))/(1+fee)
            if side=='long':
                amount=math.floor(amount/row[4]/10)*10*row[4]
            if amount<=1e-9:
                continue
            if amount*(1+fee)+used>cap+1e-7:
                raise ValueError('exposure')
            ret=row[2] if bp==7 else row[3]
            held[side]=(row[1],amount*(1+fee),amount*ret)
            audit.append(dict(entry=t,exit=row[1],side=side,notional=amount,equity=cash,
                              phase=phase,unit=ret,pnl=ret*amount))
    if held:
        raise ValueError('unclosed')
    return trades,audit


def inputs(root):
    from phase130 import phases
    data=prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')['Adaptive']
    flags={t:filters125.flags(*args)[2] for t,args in filters125.cases(root).items()}
    longs=[(t+5*M,end,units[7]/x,units[14]/x,x,flags[t])
           for t,x,_,end,units in data if BEGIN<=t<END]
    return longs,short125.streams(root)['Short'],phases(root)


def run(root):
    longs,shorts,phase=inputs(root)
    results,detail,books=[],[],{}
    for period,start,stop in PERIODS:
        left,right=([r for r in rows if start<=r[0]<stop] for rows in (longs,shorts))
        for bp in (7,14):
            ledgers={k:simulate(left,right,phase,bp,k) for k in MODES}
            for mode,(trades,audit) in ledgers.items():
                books[period,bp,mode]=audit
                base='equal' if mode in ('dynamic','equal','equal_recovery') else 'adaptive'
                original=ledgers[base][0]
                omit=top5(weekly(original))
                ref=summarize(original,omit)
                row=summarize(trades,omit)
                results.append(dict(period=period,bp=bp,mode=mode,base=base,n=len(trades),
                                    longs=sum(r['side']=='long' for r in audit),weeks=row['weeks'],
                                    net=row['total'],dd_pct=row['dd_pct'],ex5=row['own'],
                                    ex_base5=row['common'],passed=filters125.passed(row,ref)))
                for label in ('bear','sideways','bull'):
                    subset=[r for r in audit if r['phase']==label]
                    detail.append(dict(period=period,bp=bp,mode=mode,phase=label,n=len(subset),
                                       wins=sum(r['pnl']>0 for r in subset),
                                       net=math.fsum(r['pnl'] for r in subset),
                                       fixed1000=1000*math.fsum(r['unit'] for r in subset)))
    return results,detail,books


if __name__=='__main__':
    scores,detail,_=run(Path(sys.argv[1]))
    write('switch130.csv',scores)
    write('segments130.csv',detail)

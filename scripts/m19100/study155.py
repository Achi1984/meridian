"""M19.151–155. Combined phase exits on frozen ALGO and separate peer accounts."""
import sys
import math
from pathlib import Path
from collections import defaultdict
from history import guard,M
from switch130 import inputs,simulate,PERIODS,DAY
from study145 import qualifies
from study150 import observations,MODES
from exits140 import paths
from weeks import summarize,top5,weekly
from portfolio120 import write
from transfer120 import SYMBOLS

RULES=(0,151,152,153)


def decision(phase,first,strong,half,rule):
    if (phase not in ('bear','bull','sideways') or first not in (None,60,120,180)
        or type(strong)!=bool or type(half)!=bool or rule not in RULES):
        raise ValueError('invalid decision')
    if phase=='bear' and rule in (151,153) and first and not strong:
        return first,1.
    if phase=='bull' and rule in (152,153) and half:
        return 120,.5
    return None,0.


def prepare(root):
    from transfer155 import panel
    from confirmation155 import enrich
    longs,shorts,phase=inputs(root)
    changes,detail=paths(root,longs)
    first,_,flags=observations(root,longs,detail)
    groups={'ALGO':longs}
    decisions,prices={},{}
    audit=[]
    peers=panel(root)
    enrich(root,peers)
    for s in SYMBOLS:
        groups[s]=[]
    for entry,*_ in longs:
        t=entry-5*M
        k=(first[entry]-t)//M if entry in first else None
        a=flags[first[entry]][0] if k else False
        half=(entry,'half',7) in changes
        decisions['ALGO',entry]=(phase[entry//DAY*DAY],k,a,half)
        for bp in (7,14):
            for name,f in [('protect',1.),('half',.5)]:
                if (entry,name,bp) in changes:
                    prices['ALGO',entry,bp,f]=changes[entry,name,bp]
        audit.append(dict(coin='ALGO',entry=entry,phase=phase[entry//DAY*DAY],first=k,strong=a,half=half,
                          missing=sum(r[f'weak{i}'] is None for r in detail if r['signal']==t for i in (60,120,180))))
    for row in peers:
        s,t,k,h=row['coin'],row['t'],row['first'],row['hold']
        entry=t+5*M
        end=t+(h+15)*M
        guard(end)
        if (s,entry) in decisions:
            raise ValueError('duplicate')
        phase_name=phase[entry//DAY*DAY]
        decisions[s,entry]=(phase_name,k,row['strong'],row['half'])
        ret=row['returns']
        groups[s].append((entry,end,ret[h,7],ret[h,14],row['price'],True))
        for bp in (7,14):
            for minutes,f in [(k,1.),(120,.5)]:
                if minutes:
                    prices[s,entry,bp,f]=(t+(minutes+15)*M,ret[minutes,bp])
        audit.append(dict(coin=s,entry=entry,phase=phase_name,first=k,strong=row['strong'],
                          half=row['half'],missing=row['missing']))
    for r in audit:
        r['fraction']=decision(*decisions[r['coin'],r['entry']],153)[1]
    return groups,shorts,phase,decisions,prices,audit


# M19.140 ledger with a sale fraction per entry and fractional transfer quantities.
def replay(left,right,changes,bp,mode,coin):
    guard()
    events=defaultdict(list)
    for side,rows in [('long',left),('short',right if mode.startswith('equal') else [])]:
        for row in rows:
            t,end=row[:2]
            guard(end)
            if side=='long' and mode in ('recovery','equal_recovery') and not row[5]:
                continue
            events[t].append((side,row))
            events[end]
            if side=='long' and t in changes:
                events[changes[t][0]]
    fee=bp/10000
    weight=.5 if mode.startswith('equal') else 1.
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
            if side=='long' and coin=='ALGO':
                lots=math.floor(amount/row[4]/10)
                amount=lots*10*row[4]
            if amount<=1e-9:
                continue
            held[side]=amount*(1+fee)
            if math.fsum(held.values())>cap+1e-7:
                raise ValueError('budget')
            parts=[]
            if side=='long' and ts in changes:
                early,ret,f=changes[ts]
                if not ts<early<row[1] or f not in (.5,1.):
                    raise ValueError("sale terms")
                sold=lots//2*10*row[4] if coin=='ALGO' and f==.5 else f*amount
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
    groups,shorts,phase,decisions,prices,audit=prepare(root)
    scores,gates=[],[]
    for coin,rows in groups.items():
        for mode in MODES if coin=='ALGO' else ('adaptive',):
            for period,start,stop in PERIODS:
                left,right=([r for r in stream if start<=r[0]<stop] for stream in (rows,shorts))
                for bp in (7,14):
                    for rule in RULES:
                        changes={}
                        for entry,*_ in left:
                            k,f=decision(*decisions[coin,entry],rule)
                            if f:
                                end,ret=prices[coin,entry,bp,f]
                                changes[entry]=(end,ret,f)
                        trades,orders=replay(left,right,changes,bp,mode,coin)
                        if not rule:
                            if coin=='ALGO' and trades!=simulate(left,right,phase,bp,mode)[0]:
                                raise ValueError('baseline drift')
                            omit=top5(weekly(trades))
                            base=summarize(trades,omit)
                            prior=orders
                        s=summarize(trades,omit)
                        scores.append(dict(coin=coin,mode=mode,period=period,bp=bp,rule=rule,n=len(orders),
                            early=sum(('long',t) in orders and f==1 for t,(_,_,f) in changes.items()),
                            half=sum(len(parts)==2 for parts in orders.values()),
                            added=len(orders.keys()-prior.keys()),lost=len(prior.keys()-orders.keys()),
                            net=s['total'],delta=s['total']-base['total'],dd_pct=s['dd_pct'],
                            ex5=s['own'],ex_base5=s['common'],passed=qualifies(s,base)))
            for rule in RULES[1:]:
                checks=[r['passed'] for r in scores if r['coin']==coin and r['mode']==mode and
                        r['period'] in ('2024-26','2024-25','2026') and r['rule']==rule]
                if len(checks)!=6:
                    raise ValueError('gate')
                gates.append(dict(coin=coin,mode=mode,rule=rule,passed=sum(checks),accepted=all(checks)))
    ranking=[]
    for coin in ('ALGO',*SYMBOLS):
        for mode in MODES if coin=='ALGO' else ('adaptive',):
            block=[r for r in scores if r['coin']==coin and r['mode']==mode and
                   r['period']=='2024-26' and r['bp']==14]
            for rank,row in enumerate(sorted(block,key=lambda r:-r['net']),1):
                ranking.append(dict(rank=rank,**row))
    write('ranking155.csv',ranking)
    write('signals155.csv',audit)
    write('scores155.csv',scores)
    write('gates155.csv',gates)


if __name__=='__main__':
    run(Path(sys.argv[1]))

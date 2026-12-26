"""Exploratory follow-up #2693. Only static allocations. No retuning."""
from datetime import datetime, timezone
from pathlib import Path
import math
import sys
import filters125
import short125
from portfolio120 import algo, write, simulate
from weeks import prepare, weekly
from history import guard


def static(streams,bp):
    events=[]
    for name,rows in streams.items():
        for i,row in enumerate(rows):
            t,end,r7,r14=row[:4]
            guard(end)
            if t>=end or (i and rows[i-1][1]>t):
                raise ValueError('overlap')
            events.extend([(t,1,name,row),(end,0,name,None)])
    cash=1000.
    trades=[]
    held={}
    for ts,entry,name,row in sorted(events):
        if entry:
            limit=min(1000.,cash)
            fee=1+bp/10000
            budget=min(limit/len(streams),limit-sum(x[0] for x in held.values()))
            size=max(0.,budget/fee)
            if name=='ALGO':
                size=math.floor(size/row[4]/10)*10*row[4]
            ret=row[3]+(bp-14)*(row[3]-row[2])/7
            held[name]=(size*fee,size*ret)
        else:
            amount,pnl=held.pop(name)
            cash+=pnl
            if amount:
                trades.append((ts,pnl))
    return trades


def run(root):
    items=prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')['Adaptive']
    flags=filters125.cases(root)
    shorts=short125.streams(root)['Short']
    result=[]
    def year(t):
        return datetime.fromtimestamp(t/1000,timezone.utc).year
    for y in (2024,2025,2026):
        part=[p for p in items if year(p[0])==y]
        base=algo(part,0)
        recovery=algo([p for p in part if filters125.flags(*flags[p[0]])[2]],0)
        pair=[p for p in shorts if year(p[0])==y]
        for label,streams in [('base',{'ALGO':base}),('recovery',{'ALGO':recovery}),
                              ('blend',{'ALGO':base,'Short':pair})]:
            for bp in (14,15):
                trades=static(streams,bp)
                if bp==14:
                    ref=simulate(streams,bp,0)[0]
                    if len(ref)!=len(trades) or any(t!=u or abs(v-w)>1e-8 for (t,v),(u,w) in zip(ref,trades)):
                        raise ValueError('ledger discrepancy')
                weeks=sorted(weekly(trades).values(),reverse=True)
                def rest(n):
                    return math.fsum(weeks[n:]) if len(weeks)>n else None
                result.append(dict(year=y,model=label,bp=bp,n=len(trades),weeks=len(weeks),
                                   net=rest(0),ex5=rest(5),ex6=rest(6)))
    return result


if __name__=='__main__':
    write('stress125.csv',run(Path(sys.argv[1])))

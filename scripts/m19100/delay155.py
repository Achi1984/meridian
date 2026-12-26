"""Diagnostic only. Price original ALGO sales at decision +15 min."""
import json
import sys
from pathlib import Path
from history import guard,value,M
from study155 import prepare,replay,decision,PERIODS,write,summarize,weekly,top5


def run(root):
    groups,_,_,decisions,_,_=prepare(root)
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    rows,changes=[],{7:{},14:{}}
    for entry,end,_,_,x,rec in groups['ALGO']:
        t=entry-5*M
        guard(t+720*M)
        b=json.loads((root/f'm195/paths/{t}.json').read_bytes())
        hold=(end-t)//(60*M)*60
        if not 1<=(end-t)//M-hold<=6:
            raise ValueError('baseline timing')
        def delayed(k,bp):
            j=k+15
            if b[j]['time']!=t+j*M or b[j]['volume']<=0:
                raise ValueError('no execution')
            return value(t,b,rates,5,j,x,bp)/x
        rows.append((entry,t+(hold+15)*M,delayed(hold,7),delayed(hold,14),x,rec))
        k,f=decision(*decisions['ALGO',entry],153)
        if f:
            for bp in changes:
                changes[bp][entry]=(t+(k+15)*M,delayed(k,bp),f)
    output=[]
    for period,start,stop in PERIODS:
        left=[r for r in rows if start<=r[0]<stop]
        for bp in changes:
            for rule,c in [(0,{}),(153,changes[bp])]:
                trades,orders=replay(left,[],c,bp,'adaptive','ALGO')
                if rule==0:
                    omit=top5(weekly(trades))
                s=summarize(trades,omit)
                output.append(dict(period=period,bp=bp,rule=rule,n=len(orders),net=s['total'],
                                   dd_pct=s['dd_pct'],ex5=s['own'],ex_base5=s['common']))
    write('delay155.csv',output)


if __name__=='__main__':
    run(Path(sys.argv[1]))

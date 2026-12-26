"""Diagnostic only. Price original ALGO sales at decision +15 min."""
import json
import sys
from pathlib import Path
from history import guard,value,M
from study165 import terms,CASES
from fade165 import enrich
from study155 import prepare,replay,decision,PERIODS,write,summarize,weekly,top5


def run(root):
    groups,_,_,_,_,audit=prepare(root)
    enrich(root,audit)
    features={(r['coin'],r['entry']):r for r in audit}
    rates={int(k):v for k,v in json.loads((root/'m194/ALGO_bars.json').read_bytes())['rates'].items()}
    guard(max(rates))
    rows,prices=[],{}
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
        r=features['ALGO',entry]
        for k,f in [(r['first'],1.),(120,.5)]:
            if k:
                for bp in (7,14):
                    prices['ALGO',entry,bp,f]=(t+(k+15)*M,delayed(k,bp))
    output=[]
    for period,start,stop in PERIODS:
        left=[r for r in rows if start<=r[0]<stop]
        for bp in (7,14):
            controls={}
            for case in CASES:
                adjusted,c=terms(left,'ALGO',features,prices,bp,case,set())
                trades,orders=replay(adjusted,[],c,bp,'adaptive','ALGO')
                if case in ('base','153'):
                    controls[case]=trades
                parent=controls['153' if case.startswith('153+') else 'base']
                omit=top5(weekly(parent))
                s=summarize(trades,omit)
                output.append(dict(period=period,bp=bp,rule=case,n=len(orders),net=s['total'],
                                   delta=s['total']-summarize(parent,omit)['total'],
                                   dd_pct=s['dd_pct'],ex5=s['own'],ex_parent5=s['common']))
    write('delay165.csv',output)


if __name__=='__main__':
    run(Path(sys.argv[1]))

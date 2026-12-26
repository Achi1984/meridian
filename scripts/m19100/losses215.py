"""M19.211–215. Rebuild realized loss weeks from the frozen controls."""
from collections import defaultdict
import csv,math,sys
from pathlib import Path
import study195 as s
from controls205 import book
from weeks import summarize,weekly,top5
from panel205 import SYMBOLS
from portfolio120 import write
from history import guard
HERE=Path(__file__).parent

def stats(rows):
    x=summarize(rows,())
    return x['total'],sum(q<0 for q in weekly(rows).values()),x['own'],x['dd_pct']

def validate(a,b):
    if len(a)!=len(b) or any(x!=y and (x is None or y is None or abs(x-y)>1e-6) for x,y in zip(a,b)):
        raise ValueError(('disagreement',a,b))

def trends():
    data=defaultdict(list)
    for symbol in SYMBOLS:
        with (HERE/f'trades_{symbol}205.csv').open() as f:
            for r in csv.DictReader(f):
                data[symbol,r['period'],int(r['bp'])].append((int(r['exit']),float(r['pnl'])))
    return {k:weekly(v) for k,v in data.items()}

def analyze(slow,runs,check=None):
    guard()
    with (HERE/'scores195.csv').open() as f:
        previous={(r['venue'],r['period'],int(r['bp']),r['mode']):r for r in csv.DictReader(f)}
    dummy=defaultdict(lambda:dict(b=False,v=False,sigma=defaultdict(float)))
    spot=trends()
    summary,coverage,phases=[],[],[]
    logs=defaultdict(list)
    for key,algo,changes,_,sat,_,_ in runs:
        v,p,bp=key['venue'],key['period'],key['bp']
        if p not in ('2022-23','2024-26'):
            continue
        tables={}
        for label in ('algo','183'):
            mode='algo' if label=='algo' else 'algo_long'
            trades,j,_,_=s.core.ledger(dict(algo=algo,long=sat),changes,bp,mode,dummy,False)
            a=stats(trades)
            if check:
                validate(a,check(trades))
            ref=previous[v,p,bp,label]
            validate((a[0],a[2],a[3]),tuple(float(ref[k]) for k in ('net','ex5','dd_pct')))
            w=weekly(trades)
            tables[label]=w
            tables[label+'_half']=weekly(book(algo,sat,changes,bp,label=='183',True)[0])
            losses={i for i in w if w[i]<0}
            summary.append(dict(**key,base=label,net=a[0],loss_weeks=a[1],ex5=a[2],drawdown=a[3],
                active=len(w),loss_pnl=math.fsum(w[i] for i in losses),worst=min(w.values()),
                worst_week='%d-W%02d'%min(w,key=w.get)))
            contributions=defaultdict(list)
            for x in j:
                d=x['entry']//s.DAY*s.DAY
                contributions[x['sleeve'],slow[d]].append((x['exit'],x['pnl']))
            attributed=0
            for (sleeve,phase),rows in sorted(contributions.items()):
                part=weekly(rows)
                amount=math.fsum(part.get(i,0) for i in losses)
                attributed+=amount
                phases.append(dict(**key,base=label,sleeve=sleeve,phase=phase,exits=len(rows),
                    total=math.fsum(part.values()),in_loss_weeks=amount))
            validate([attributed],[summary[-1]['loss_pnl']])
            for symbol in SYMBOLS:
                other=spot[symbol,p,bp]
                omit=set(top5(other))
                coverage.append(dict(**key,base=label,symbol=symbol,losses=len(losses),
                    positive=sum(other.get(i,0)>0 for i in losses),
                    offset=sum(other.get(i,0)+w[i]>=0 for i in losses),
                    contribution=math.fsum(other.get(i,0) for i in losses),
                    ex5=math.fsum(other.get(i,0) for i in losses-omit)))
        weeks=set().union(*(b.keys() for b in tables.values()))
        for i in sorted(weeks):
            values={k:b.get(i,0.) for k,b in tables.items()}
            logs[v].append(dict(period=p,bp=bp,week='%d-W%02d'%i,**values,
                both_negative=values['algo']<0 and values['183']<0))
    write('losses215.csv',summary)
    write('coverage215.csv',coverage)
    write('phase215.csv',phases)
    for v,rows in logs.items():
        write('weekly_'+v+'215.csv',rows)

if __name__=='__main__':
    import ref240
    root=Path(sys.argv[1])
    slow,fast=s.phases185.build(root)
    analyze(slow,s.runs(root,slow,fast),ref240.summarize)

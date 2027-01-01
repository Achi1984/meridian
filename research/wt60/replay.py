"""Research only. All balance calculations use fractions of starting trade equity."""
import csv
from collections import defaultdict
from datetime import datetime,timezone
from math import prod
from signals import candidates
from exits import exit_parts

HEADER='group period rule signals trades missing wins end dd_pct stress minus3 partial invalid'.split()


def settle(data,rates,gaps,item,end,way):
    j,_,s,_,d,lo,hi=item
    if way=='follow':
        d=-d
    bars=data[s]
    p=bars[j][0]
    parts=exit_parts(bars,j,end,d,lo,hi,way=='adaptive')
    last=parts[-1][0]
    if any(j<t<=last for t in gaps[s]):
        return last,None
    gain=0.
    turnover=1.
    for i,w,q,_ in parts:
        carry=sum(bars[t][0]*rates[s][t] for t in range(j+1,i+1) if t in rates[s])
        gain+=w*d*(q-p-carry)/p
        turnover+=w*q/p
    reasons=[x[3] for x in parts]
    return last,(j//96, (gain-.0007*turnover)*2/3, (gain-.0014*turnover)*2/3,
                 int('half' in reasons),int('invalid' in reasons))


def summary(trades):
    equity=peak=150.
    dd=0.
    days=defaultdict(lambda:1.)
    for day,r,*_ in trades:
        equity*=max(0,1+r)
        peak=max(peak,equity)
        dd=max(dd,1-equity/peak)
        days[day]*=1+r
    top=sorted(days,key=days.get,reverse=True)[:3]
    return [len(trades),sum(r[1]>0 for r in trades),round(equity,4),round(100*dd,4),
            round(150*prod(max(0,1+r[2]) for r in trades),4),
            round(150*prod(1+r[1] for r in trades if r[0] not in top),4),
            sum(r[3] for r in trades),sum(r[4] for r in trades)]


def replay(data,rates,gaps,items,start,end,ways):
    trades={w:[] for w in ways}
    free=start
    missing=0
    for item in items:
        if not free<=item[0]<end:
            continue
        legs={w:settle(data,rates,gaps,item,end,w) for w in ways}
        free=1+max(x[0] for x in legs.values())
        if any(x[1] is None for x in legs.values()):
            missing+=1
            continue
        for w,(_,result) in legs.items():
            trades[w].append(result)
    return missing,{w:summary(v) for w,v in trades.items()}


def run(data,rates,gaps,oi,events):
    book={s:candidates(s,data,rates,gaps,oi,events) for s in data if s!='BTC'}
    end=len(data['BTC'])
    split=(datetime(2026,6,1)-datetime(2025,11,30)).days*96
    groups={'core':['SOL','SUI','HYPE'],'transfer':['ALGO','WLD','DOT']}
    groups.update({s:[s] for s in sorted(book)})
    output=[]
    for group,coins in groups.items():
        if not all(s in book for s in coins):
            continue
        periods=[('year',97,end)]
        if len(coins)>1:
            periods.extend([('first',97,split),('second',split,end)])
        for label,start,stop in periods:
            for signal in ['base','burst','fade','joint','regime']:
                if signal=='regime' and not all(oi[s] for s in coins):
                    continue
                items=sorted(t for s in coins for t in book[s][signal] if start<=t[0]<stop)
                ways=['plain']
                if signal in ('burst','fade'):
                    ways+=['follow']
                if signal=='fade':
                    ways+=['adaptive']
                comparisons=[[w] for w in ways]+[['plain',w] for w in ways[1:]]
                for pair in comparisons:
                    if len(coins)==1 and len(pair)>1:
                        continue
                    missing,metrics=replay(data,rates,gaps,items,start,stop,pair)
                    for w,m in metrics.items():
                        key=signal+'_'+w if len(pair)==1 else signal+'_pair_'+pair[-1]+'_'+w
                        row=[group,label,key,len(items),m[0],missing,*m[1:]]
                        output.append(row)
                        print('W60 '+','.join(map(str,row)),flush=True)
    return output


if __name__=='__main__':
    from collect import get
    rows=run(*get(with_oi=True))
    with open('results.csv','w',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([HEADER]+rows)

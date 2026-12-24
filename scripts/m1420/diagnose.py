"""Exploratory paired diagnostics under #2414. Only pre-entry features."""
from datetime import datetime,date,timedelta,timezone
from collections import defaultdict
from statistics import median,mean
from pathlib import Path
from math import isfinite
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from study import load,rows,scan,COINS,MONTHS,BAR
from check1420.reference import veto


def flags(old,new,funding,sell):
    oi=None if not old or not new or min(float(old),float(new))<=0 else float(new)/float(old)-1
    if not 0<=sell<=1 or (oi is not None and (not isfinite(oi) or oi<=-1)):
        raise ValueError('bad inputs')
    decision=None
    if oi is not None and funding is not None:
        decision=sum([oi>0,funding>0,sell>.55])>=2
    if veto(oi,funding,sell)!=decision:
        raise ValueError('veto mismatch')
    return decision


def events(root,oi):
    groups=defaultdict(list)
    for x in scan(root):
        if x['accept']:
            groups[x['entry'][:7],x['coin']].append(x)
    seen=set()
    for m in MONTHS:
        bars={c:load(root,c,m) for c in COINS+['BTC']}
        for c in COINS:
            start,b,rates=bars[c]
            raw=list(rows(root,c,m,'15m'))
            for x in groups[m,c]:
                t=int(datetime.fromisoformat(x['entry']).timestamp())
                i=(t*1000-start)//BAR
                seen.add((c,t))
                old,new=oi[c,t]
                funding=rates[max(j for j in rates if j<i)]
                volume=b[i-1][4]
                med=median(z[4] for z in b[i-97:i-1])
                sell=1-float(raw[i-1][9])/volume
                block=flags(old,new,funding,sell)
                def change(k):
                    z=bars[k][1]
                    return z[i-1][3]/z[i-97][3]-1
                btc=change('BTC')
                breadth=sum(change(k)>0 for k in COINS)
                yield dict(week=x['week'],coin=c,t=t,btc=100*btc,breadth=breadth,
                           vol=volume/med,block=block,regime=btc>0 and breadth>=8,
                           net=x['filtered_dynamic'],stress=x['stress_filtered_dynamic'])
    if seen!=set(oi) or len(seen)!=871:
        raise ValueError('event mismatch')


def totals(data):
    return dict(n=len(data),net=round(sum(x['net'] for x in data),2),
                stress=round(sum(x['stress'] for x in data),2),
                wins=sum(x['net']>0 for x in data),loss30=sum(x['net']<=-30 for x in data))


def profile(data):
    values=totals(data)
    for k in ('btc','breadth','vol'):
        values[k]=round(median(x[k] for x in data),3) if data else None
    return values


def report(data):
    weeks={(date(2024,12,30)+timedelta(weeks=j)).strftime('%G-%V'):[] for j in range(101)}
    for x in data:
        weeks[x['week']].append(x)
    order=sorted(weeks,key=lambda w:-sum(x['net'] for x in weeks[w]))
    top=set(order[:5])
    loss={w for w in weeks if sum(x['net'] for x in weeks[w])<0}
    for name,ids in [('top5',top),('loss',loss),('rest',set(weeks)-top-loss)]:
        print(name,len(ids),profile([x for x in data if x['week'] in ids]))
    for w in order[:5]:
        print(w,profile(weeks[w]))
    with open('weeks.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=['week',*profile(data)])
        out.writeheader()
        for w in weeks:
            out.writerow(dict(week=w,**profile(weeks[w])))
    def paired(x):
        return x['block'] is not None
    with open('filters.csv','w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=['period','test',*totals(data),'ex5'])
        out.writeheader()
        for period in ('all','2025','2026'):
            sample=[x for x in data if period=='all' or datetime.fromtimestamp(x['t'],timezone.utc).year==int(period)]
            for name,test in [('base',lambda x:True),('paired',paired),('veto',lambda x:x['block'] is False),
                              ('excluded',lambda x:x['block'] is True),('regime',lambda x:x['regime'])]:
                selected=[x for x in sample if test(x)]
                sums=defaultdict(float)
                for x in selected:
                    sums[x['week']]+=x['net']
                out.writerow(dict(period=period,test=name,**totals(selected),
                                  ex5=round(sum(sorted(sums.values())[:-5]),2) if len(sums)>5 else None))


if __name__=='__main__':
    with open(sys.argv[2]) as f:
        table=list(csv.reader(f))
    oi={(c,int(t)):(a,b) for c,t,a,b in table}
    if len(oi)!=len(table):
        raise ValueError('duplicate OI')
    report(list(events(Path(sys.argv[1]),oi)))

"""Chronological research replay #2429, never connected to trade services."""
import csv,sys
from functools import lru_cache
from collections import defaultdict, Counter
from datetime import datetime,timezone
from math import sqrt,log,isfinite
from statistics import median
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1440'))
from trial40 import OLD,NEW,EARLY,LATE,load,longs,triggers,Replay,write
from check1445.reference import score
BAR=900000
RULES=('base','veto','points','pause')


def prior_bound(sample):
    groups=defaultdict(list)
    for week,value in sample:
        groups[week].append(value)
    n,g=len(sample),len(groups)
    if n<30 or g<8:
        return None
    mu=sum(v for _,v in sample)/n
    var=sum((sum(v)-len(v)*mu)**2 for v in groups.values())*g/(g-1)/n**2
    return mu+1.645*sqrt(var)


def features(b,quotes,i,coin):
    if i<97:
        raise ValueError('history')
    def ret(c):
        return b[c][i-1][3]/b[c][i-97][3]-1
    btc=b['BTC']
    vol=sqrt(sum(log(btc[j][3]/btc[j-1][3])**2 for j in range(i-96,i)))
    pos=sum(ret(c)>0 for c in b if c!='BTC')
    total=len(b)-1
    q=quotes[i-96:i]
    turnover=sum(q[-4:])
    points=sum([ret('BTC')>0,vol<=.05,2*pos>=total,turnover>=1e6])
    if points!=score(ret('BTC'),vol,pos,total,turnover):
        raise ValueError('score mismatch')
    values=[1e6*abs(b[coin][j][3]/b[coin][j-1][3]-1)/v
            for j,v in enumerate(q,i-96) if v>0 and isfinite(v)]
    return dict(score=points,turnover=turnover,amihud=median(values) if values else None,
                btc=ret('BTC'),vol=vol,positive=pos,total=total)


def data(roots,basket,m):
    late=m in LATE
    parent=roots[int(late)]
    source=parent if (basket=='old')==late else roots[2]
    start,btc,_,_=load(parent,'BTC',m)
    b,r,q={'BTC':btc},{},{}
    for c in OLD if basket=='old' else NEW:
        try:
            _,bars,rates,quotes=load(source,c,m)
        except (FileNotFoundError,ValueError):
            if (m,c) not in gaps():
                raise
            continue
        if (m,c) in gaps():
            raise ValueError('coverage changed')
        b[c],r[c],q[c]=bars,rates,quotes
    return start,b,r,q


@lru_cache(None)
def gaps():
    missing=set()
    for name in ('missing','coverage'):
        with (ROOT/'m1440'/(name+'.csv')).open() as f:
            missing.update((x['month'],x['coin']) for x in csv.DictReader(f) if x['status']!='ok')
    return missing


def signals(b,r,q,start,m,basket):
    events=defaultdict(dict)
    for c in q:
        shorts=set(triggers(b[c],q[c]))
        for i in longs(b[c],b['BTC']):
            t=(start+i*BAR)//1000
            dt=datetime.fromtimestamp(t,timezone.utc)
            bars=b[c]
            n=32 if bars[i+15][3]>max(bars[i][0],bars[i+11][3]) else 16
            qty=1000/bars[i][0]
            gross=qty*(bars[i+n][0]-bars[i][0])
            fees=.0007*qty*(bars[i+n][0]+bars[i][0])
            funding=qty*sum(r[c].get(j,0)*bars[j][0] for j in range(i+1,i+n+1))
            events[i][c]=dict(basket=basket,month=m,coin=c,t=t,week=dt.strftime('%G-%V'),
                conflict=int(i in shorts),**features(b,q[c],i,c),gross=gross,fees=fees,
                funding=funding,net=gross-fees-funding,filled=0,amount=0)
    return events


def permit(rule,x,paused):
    if rule=='base':
        return True
    if x['conflict']:
        return False
    if rule=='points':
        return x['score']>=3
    if rule=='pause':
        return x['score'] not in paused
    return rule=='veto'


def advance(a,rule,start,b,r,events,paused,record=False):
    before=a.cash
    traded=a.count['trades']
    eligible=0
    for i in range(97,len(b['BTC'])):
        if i not in events and not a.open:
            continue
        orders={c:True for c,x in events.get(i,{}).items() if permit(rule,x,paused)}
        eligible+=len(orders)
        a.step(start,i,b,r,orders)
        if record:
            for c in orders:
                if c in a.open and a.open[c][0]==i:
                    events[i][c].update(filled=1,amount=a.open[c][1])
    if a.open:
        raise ValueError('unsettled')
    return eligible,a.count['trades']-traded,a.cash-before


def execute(roots,basket):
    history=defaultdict(list)
    monthly,events_out,decisions=[],[],[]
    accounts={(k,f):Replay('long',f) for k in RULES for f in (7,14)}
    stable=set(OLD if basket=='old' else NEW)-{c for _,c in gaps()}
    common=[]
    for m in EARLY+LATE:
        if m in ('2022-01','2025-01'):
            audit=Replay('long',7)
            fixed=Replay('long',7)
        start,b,r,q=data(roots,basket,m)
        paused=set()
        for s in range(5):
            bound=prior_bound(history[s])
            if bound is not None and bound<0:
                paused.add(s)
            decisions.append(dict(basket=basket,month=m,score=s,n=len(history[s]),
                upper=round(bound,5) if bound is not None else None,paused=int(s in paused)))
        events=signals(b,r,q,start,m,basket)
        obs=[x for batch in events.values() for x in batch.values()]
        _,_,net=advance(audit,'veto',start,b,r,events,set(),True)
        if abs(net-sum(x['net']*x['amount']/1000 for x in obs))>1e-6:
            raise ValueError('ledger discrepancy')
        stable_events={i:{c:x for c,x in batch.items() if c in stable} for i,batch in events.items()}
        _,_,fixed_net=advance(fixed,'veto',start,b,r,stable_events,set())
        if m>='2023-01':
            for (k,f),a in accounts.items():
                n,trades,change=advance(a,k,start,b,r,events,paused)
                monthly.append(dict(basket=basket,month=m,rule=k,bps=f,eligible=n,trades=trades,
                    net=round(change,5),equity=round(a.cash+1000,5)))
        for x in obs:
            if not x['conflict']:
                history[x['score']].append((x['week'],x['net']))
        events_out.extend(obs)
        if m in ('2024-12','2026-11'):
            expected={('old','2024-12'):-1901.14,('old','2026-11'):1523.44,
                      ('new','2024-12'):-1073.81,('new','2026-11'):931.12}
            if round(audit.cash-4000,2)!=expected[basket,m]:
                raise ValueError('M14.40 mismatch')
            common.append(dict(basket=basket,end=m,coins=' '.join(sorted(stable)),
                net=round(fixed.cash-4000,2),dd_pct=round(fixed.dd_pct,2),trades=fixed.count['trades']))
    results=[]
    for (k,f),a in accounts.items():
        row=a.summary()
        results.append(dict(basket=basket,rule=k,bps=f,trades=row['trades'],net=row['net'],
            dd_pct=row['dd_pct'],ex5=row['ex5'],**{str(y):round(a.year[y],2) for y in range(2023,2027)}))
    weekly=[]
    start=datetime(2023,1,1,tzinfo=timezone.utc)
    from datetime import timedelta
    for i in range(0,(datetime(2026,12,1,tzinfo=timezone.utc)-start).days):
        dt=start+timedelta(days=i)
        if i and dt.weekday():
            continue
        w=dt.strftime('%G-%V')
        weekly.append(dict(basket=basket,week=w,**{k+str(f):round(a.weeks.get(w,0),6) for (k,f),a in accounts.items()}))
    return events_out,results,monthly,decisions,common,weekly


if __name__=='__main__':
    runs=[execute(list(map(Path,sys.argv[1:])),k) for k in ('old','new')]
    for i,name in enumerate(('events','results','months','decisions','common','weekly')):
        write(name,runs[0][i]+runs[1][i])

"""Offline-only replay #2435. Prices, costs and week attribution as in #2434."""
import sys
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime, timezone
from math import sqrt, isclose
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1450'))
from replay50 import data, signals, permit, read, write, BAR, EARLY, LATE
from walk import triggers
from check1455.reference import exit_now
from portfolio import changes, veto, Account

RULES=('pause','extend','trail','short','riskL','riskS','mix')
SCALED=('riskL','riskS','mix')


def leave(age,entry,last,hour,peak,trail):
    decision=(age>=64 or (age in (16,32) and last<=max(entry,hour))
            or (trail and age>=32 and last<=.98*peak))
    if decision!=exit_now(age,entry,last,hour,peak,trail):
        raise ValueError("exit mismatch")
    return decision


def end(b,j,side,k):
    extended=k in ('extend','trail')
    peak=0.
    for i in range(j+1,min(j+65,len(b))):
        age=i-j
        last=b[i-1][3]
        peak=max(last,peak)
        if i==len(b)-1:
            return i
        if age<16:
            continue
        if extended:
            if leave(age,b[j][0],last,b[i-5][3],peak,k=='trail'):
                return i
        elif age==32 or (age==16 and (side*(last-b[j][0])<=0 or side*(last-b[i-5][3])<=0)):
            return i
    raise ValueError('incomplete path')


def paired(b,r,j,amount,k,fee):
    i=end(b,j,1,k)
    qty=amount/b[j][0]
    funding=sum(r.get(t,0)*b[t][0] for t in range(j+1,i+1))
    return i-j,qty*(b[i][0]-b[j][0]-funding-fee*(b[i][0]+b[j][0]))


def size(ret):
    vol=sqrt(sum(v*v for v in ret))
    return min(1000.,25/vol) if vol else 1000.


def combine(long,short,raw_long=None):
    if raw_long is not None:
        short={c:s for c,s in short.items() if c not in raw_long}
    return {c:1 if c in long else -1 for c in set(long)^set(short)}


class Book(Account):
    def __init__(self,k,f):
        super().__init__(k,'fixed' if k not in SCALED else 'risk',f)
        self.cash-=1000
        self.closed=[]
        self.sides=Counter()
        self.hours=0

    def step(self,start,i,b,r,orders):
        marked=0.
        for c,(j,amt,s,paid,week) in list(self.open.items()):
            v=amt*b[c][i][0]/b[c][j][0]
            paid+=s*v*r[c].get(i,0)
            value=amt+s*(v-amt)-paid-self.fee*v
            if value<=0:
                raise ValueError('collateral')
            age=i-j
            exit_now=i==len(b[c])-1
            if self.rule in ('extend','trail'):
                if age>=16:
                    last=b[c][i-1][3]
                    peak=max(x[3] for x in b[c][j:i])
                    exit_now |= leave(age,b[c][j][0],last,b[c][i-5][3],peak,self.rule=='trail')
            else:
                exit_now |= age==32 or (age==16 and
                    (s*(b[c][i-1][3]-b[c][j][0])<=0 or s*(b[c][i-1][3]-b[c][i-5][3])<=0))
            if exit_now:
                self.cash+=value
                net=s*(v-amt)-paid-self.fee*(amt+v)
                self.weeks[week]+=net
                self.closed.append(net)
                self.sides[s]+=net
                self.hours+=age/4
                del self.open[c]
            else:
                self.open[c]=(j,amt,s,paid,week)
                marked+=value
        self.mark(1000+self.cash+marked)
        fills=[]
        for c in sorted(orders):
            s=orders[c]
            if c in self.open or len(self.open)>=4 or self.cash<=1e-8:
                continue
            if self.rule in SCALED and sum(x[2]==s for x in self.open.values())>=2:
                continue
            ret=changes(b[c],i)
            if any(veto(ret,[s*x[2]*v for v in changes(b[d],i)]) for d,x in self.open.items()):
                continue
            amt=min(size(ret) if self.rule in SCALED else 1000.,self.cash/(1+self.fee))
            self.cash-=amt*(1+self.fee)
            week=datetime.fromtimestamp((start+i*BAR)/1000,timezone.utc).strftime('%G-%V')
            self.open[c]=(i,amt,s,0.,week)
            marked+=amt*(1-self.fee)
            fills.append((c,amt))
        self.mark(1000+self.cash+marked)
        return fills


def run(roots,basket):
    accounts={(k,f):Book(k,f) for k in RULES for f in (7,14)}
    decisions=[x for x in read('decisions') if x['basket']==basket]
    fills=[]
    same=defaultdict(Counter)
    for m in EARLY+LATE:
        if m<'2023-01':
            continue
        start,b,r,q=data(roots,basket,m)
        d={int(x['score']):int(x['paused']) for x in decisions if x['month']==m}
        if set(d)!=set(range(5)):
            raise ValueError('decision')
        paused={s for s in d if d[s]}
        events=signals(b,r,q,start,m,basket)
        shorts=defaultdict(dict)
        for c in q:
            for i in triggers(b[c],q[c]):
                shorts[i][c]=-1
        for i in range(97,len(b['BTC'])):
            long={c:1 for c,x in events.get(i,{}).items() if permit('pause',x,paused)}
            short=shorts.get(i,{})
            mix=combine(long,short,events.get(i,{}))
            for (k,f),a in accounts.items():
                orders=mix if k=='mix' else short if k in ('short','riskS') else long
                if not orders and not a.open:
                    continue
                entries=a.step(start,i,b,r,orders)
                if k!='pause':
                    continue
                for c,amt in entries:
                    x=events[i][c]
                    _,base=paired(b[c],r[c],i,amt,'pause',a.fee)
                    if f==7:
                        prev=max((j for j in r[c] if j<i),default=None)
                        fills.append(dict(basket=basket,coin=c,week=x['week'],t=x['t'],net=base,
                            turnover=x['turnover'],vol=x['vol'],funding=r[c].get(prev)))
                    for mode in ('extend','trail'):
                        bars,net=paired(b[c],r[c],i,amt,mode,a.fee)
                        stats=same[mode,f]
                        stats['n']+=1
                        stats['net']+=net
                        stats['delta']+=net-base
                        stats['beyond8']+=bars>32
                        stats['better']+=net>base+1e-8
                        stats['worse']+=net<base-1e-8
        if any(a.open for a in accounts.values()):
            raise ValueError('month end')
    rows=[]
    for ref in read('weekly'):
        if ref['basket']!=basket:
            continue
        w=ref['week']
        values={k+str(f):round(a.weeks.get(w,0),6) for (k,f),a in accounts.items()}
        for p in ('pause7','pause14'):
            if float(ref[p])!=values[p]:
                raise ValueError(('reference',basket,w,p,ref[p],values[p]))
        rows.append(dict(basket=basket,week=w,**values))
    summary=[]
    for (k,f),a in accounts.items():
        v=[a.weeks.get(x['week'],0) for x in rows]
        net=sum(v)
        if len(v)!=206 or abs(net-(a.cash-4000))>.00001 or abs(net-sum(a.closed))>.00001:
            raise ValueError('account')
        summary.append(dict(basket=basket,rule=k,bp=f,trades=len(a.closed),net=round(net,2),
            dd_pct=round(a.dd_pct,2),ex5=round(sum(sorted(v)[:-5]),2),
            ex5trades=round(sum(sorted(a.closed)[:-5]),2),long_net=round(a.sides[1],2),
            short_net=round(a.sides[-1],2),mean_hours=round(a.hours/len(a.closed),2)))
    matched=[]
    for (k,f),s in same.items():
        if not isclose(s['net']-s['delta'],accounts['pause',f].cash-4000,abs_tol=1e-5):
            raise ValueError('matched')
        matched.append(dict(basket=basket,rule=k,bp=f,**{key:round(v,2) for key,v in s.items()}))
    return rows,summary,matched,fills


if __name__=='__main__':
    runs=[run(list(map(Path,sys.argv[1:])),k) for k in ('old','new')]
    for i,name in enumerate(('weekly','results','matched','fills')):
        write(name,runs[0][i]+runs[1][i])

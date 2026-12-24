"""M14.56/57/60. Offline replay #2438. No access to trading services."""
import csv
import sys
from pathlib import Path
from dataclasses import dataclass

from datetime import datetime,timezone
from math import isclose
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1455'))
from run55 import (data,signals,permit,EARLY,LATE,BAR,changes,veto,Account,
                   read,write)
from paired55 import intervals

RULES=('pause','extend','priority','half','rotate','switch','rank')


@dataclass
class Position:
    key:tuple
    entry:float
    amount:float
    week:str
    paid:float=0.
    realized:float=0.
    first:float=0.
    before:float=0.

    def value(self,price,fee):
        return self.amount*price/self.entry*(1-fee)-self.paid


class Desk(Account):
    def __init__(self,k,f):
        super().__init__(k,'fixed',f)
        self.cash-=1000
        self.split=k in ('half','rotate')
        self.rank=k in ('priority','rotate','rank')
        self.switch=k in ('priority','rotate','switch')
        self.blocked={}
        self.done={}
        self.used=self.slots=0
        self.extended=set()

    def sell(self,c,price,half=False):
        p=self.open[c]
        proceeds=p.value(price,self.fee)
        pnl=proceeds-p.amount*(1+self.fee)
        if half:
            self.cash+=proceeds/2
            p.first=price
            p.before=p.paid
            p.realized=pnl/2
            p.amount/=2
            p.paid/=2
            self.count['partials']+=1
            return
        self.cash+=proceeds
        pnl+=p.realized
        if p.first:
            from check1460.reference import pnl as reference
            ref=reference(2*p.amount,p.entry,p.first,price,self.fee,p.before,2*p.paid-p.before)
            if not isclose(pnl,ref,abs_tol=1e-7):
                raise ValueError('partial mismatch')
        self.done[p.key]=pnl
        self.weeks[p.week]+=pnl
        del self.open[c]
        self.extended.discard(c)

    def step(self,start,i,b,r,orders):
        for c,p in list(self.open.items()):
            age=i-p.key[1]
            price=b[c][i][0]
            p.paid+=p.amount*price/p.entry*r[c].get(i,0)
            if p.value(price,self.fee)<=0:
                raise ValueError('collateral')
            if age==64 or i==len(b[c])-1:
                self.sell(c,price)
            elif age in (16,32):
                if (age==32 and self.rule=='pause') or b[c][i-1][3]<=max(p.entry,b[c][i-5][3]):
                    self.sell(c,price)
                elif age==32:
                    self.extended.add(c)
                    if self.split:
                        self.sell(c,price,True)
        def mark():
            self.mark(1000+self.cash+sum(p.value(b[c][i][0],self.fee) for c,p in self.open.items()))
        mark()
        for c in sorted(orders,key=lambda x:(-orders[x]['turnover'] if self.rank else 0,x)):
            key=(start,i,c)
            ret=changes(b[c],i)
            conflicts={d for d in self.open if d==c or veto(ret,changes(b[d],i))}
            reason=('same' if c in conflicts else 'correlation' if conflicts else
                    'slots' if len(self.open)>=4 else 'cash' if self.cash<=1e-8 else '')
            if reason:
                eligible=[d for d in self.extended if conflicts<={d}]
                if not self.switch or not eligible:
                    self.blocked[key]=reason
                    continue
                d=min(eligible,key=lambda x:(self.open[x].key[1],x))
                self.sell(d,b[d][i][0])
                self.count['switches']+=1
            amt=min(1000.,self.cash/(1+self.fee))
            if amt<=0 or len(self.open)>=4 or c in self.open:
                raise ValueError('capacity')
            self.cash-=amt*(1+self.fee)
            self.open[c]=Position(key,b[c][i][0],amt,orders[c]['week'])
            self.count['trades']+=1
        mark()
        self.slots+=len(self.open)
        self.used+=sum(p.amount for p in self.open.values())


def run(roots,basket):
    accounts={(k,f):Desk(k,f) for k in RULES for f in (7,14)}
    decisions=[x for x in read('decisions') if x['basket']==basket]
    misses=[]
    bars=0
    for m in EARLY+LATE:
        if m<'2023-01':
            continue
        start,b,r,q=data(roots,basket,m)
        d={int(x['score']):int(x['paused']) for x in decisions if x['month']==m}
        if set(d)!=set(range(5)):
            raise ValueError('decisions')
        paused={s for s in d if d[s]}
        events=signals(b,r,q,start,m,basket)
        bars+=len(b['BTC'])
        for i in range(97,len(b['BTC'])):
            orders={c:x for c,x in events.get(i,{}).items() if permit('pause',x,paused)}
            for a in accounts.values():
                if a.open or orders:
                    a.step(start,i,b,r,orders)
        if any(a.open for a in accounts.values()):
            raise ValueError('month edge')
        for f in (7,14):
            base=accounts['pause',f]
            ext=accounts['extend',f]
            for key in sorted(base.done.keys()-ext.done.keys()):
                t,j,c=key
                if t!=start:
                    continue
                misses.append(dict(basket=basket,bp=f,utc=datetime.fromtimestamp(
                    (t+j*BAR)/1000,timezone.utc).isoformat(),coin=c,reason=ext.blocked[key],
                    baseline=round(base.done[key],4),
                    **{k:round(accounts[k,f].done[key],4) if key in accounts[k,f].done else ''
                       for k in ('priority','half','rotate')}))
    weekly=[]
    with (ROOT/'m1455/weekly.csv').open() as src:
        for x in csv.DictReader(src):
            if x['basket']!=basket:
                continue
            w=x['week']
            vals={k+str(f):round(a.weeks.get(w,0),6) for (k,f),a in accounts.items()}
            for k in ('pause7','pause14','extend7','extend14'):
                if abs(float(x[k])-vals[k])>.0000011:
                    raise ValueError((basket,w,k,x[k],vals[k]))
            weekly.append(dict(basket=basket,week=w,**vals))
    result=[]
    for (k,f),a in accounts.items():
        v=[a.weeks.get(x['week'],0) for x in weekly]
        net=sum(v)
        if (len(v)!=206 or len(a.done)!=a.count['trades'] or
                abs(net-sum(a.done.values()))>1e-5 or abs(net-a.cash+4000)>1e-5):
            raise ValueError('ledger')
        delta=[z-accounts['pause',f].weeks.get(x['week'],0) for z,x in zip(v,weekly)]
        lo,hi=intervals(delta) if f==7 and k!='pause' else (None,None)
        result.append(dict(basket=basket,rule=k,bp=f,trades=len(a.done),net=round(net,2),
            dd_pct=round(a.dd_pct,2),ex5=round(sum(sorted(v)[:-5]),2),
            avg_nominal=round(a.used/bars,2),slot_hours=a.slots/4,
            per1000days=round(net*96000/a.used,2),partials=a.count['partials'],
            switches=a.count['switches'],missed=len(accounts['pause',f].done.keys()-a.done.keys()),
            added=len(a.done.keys()-accounts['pause',f].done.keys()),
            delta=round(sum(delta),2),p05=lo,p95=hi))
    return weekly,result,misses


if __name__=='__main__':
    runs=[run(list(map(Path,sys.argv[1:])),k) for k in ('old','new')]
    for i,name in enumerate(('weekly','results','missed')):
        write(name,runs[0][i]+runs[1][i])

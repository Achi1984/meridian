"""M14.61–65. Offline replay #2441. No access to trading services."""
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

from walk import prior_bound,load
from extra65 import load as extra
from fetch65 import MONTHS,EXTRA
from check1465.reference import strength
from collections import defaultdict
RULES=('pause','btc','eth','both','switch','quality')


def ret(b,i):
    if i<97:
        raise ValueError('warmup')
    return b[i-1][3]/b[i-97][3]-1


def flags(coin,btc,eth):
    v=(coin>btc,coin>eth,coin>max(btc,eth))
    if v!=strength(coin,btc,eth):
        raise ValueError('reference mismatch')
    return dict(zip(('btc','eth','both'),v))


def allowed(k,enter,held):
    return k=='switch' or (k=='quality' and enter and not held)



@dataclass
class Position:
    key:tuple
    entry:float
    amount:float
    week:str
    paid:float=0.
    def value(self,price,fee):
        return self.amount*price/self.entry*(1-fee)-self.paid


class Desk(Account):
    def __init__(self,k,f):
        super().__init__(k,'fixed',f)
        self.cash-=1000
        self.blocked={}
        self.done={}
        self.used=self.slots=0
        self.extended=set()

    def sell(self,c,price):
        p=self.open[c]
        proceeds=p.value(price,self.fee)
        pnl=proceeds-p.amount*(1+self.fee)
        self.cash+=proceeds
        self.done[p.key]=pnl
        self.weeks[p.week]+=pnl
        del self.open[c]
        self.extended.discard(c)

    def step(self,start,i,b,r,orders,eth):
        for c,p in list(self.open.items()):
            age=i-p.key[1]
            price=b[c][i][0]
            p.paid+=p.amount*price/p.entry*r[c].get(i,0)
            if p.value(price,self.fee)<=0:
                raise ValueError('collateral')
            if age==64 or i==len(b[c])-1:
                self.sell(c,price)
            elif age in (16,32):
                if (age==32 and self.rule not in ('switch','quality')) or b[c][i-1][3]<=max(p.entry,b[c][i-5][3]):
                    self.sell(c,price)
                elif age==32:
                    self.extended.add(c)
        def mark():
            self.mark(1000+self.cash+sum(p.value(b[c][i][0],self.fee) for c,p in self.open.items()))
        mark()
        for c in sorted(orders):
            key=(start,i,c)
            returns=changes(b[c],i)
            conflicts={d for d in self.open if d==c or veto(returns,changes(b[d],i))}
            reason=('same' if c in conflicts else 'correlation' if conflicts else
                    'slots' if len(self.open)>=4 else 'cash' if self.cash<=1e-8 else '')
            if reason:
                eligible=[d for d in self.extended if conflicts<={d} and
                          allowed(self.rule,orders[c]['both'],
                                  flags(ret(b[d],i),ret(b['BTC'],i),ret(eth,i))['both'])]
                if not eligible:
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
    history=defaultdict(list)
    inputs={}
    coverage=[]
    decisions=[x for x in read('decisions') if x['basket']==basket]
    for m in MONTHS:
        if basket=='extra':
            if m not in LATE:
                continue
            start,btc,_,_=load(roots[1],'BTC',m)
            b,r,q={'BTC':btc},{},{}
            for c in EXTRA:
                try:
                    _,bars,rates,quotes=extra(roots[3],c,m)
                except (ValueError,FileNotFoundError) as err:
                    coverage.append(dict(month=m,coin=c,status=str(err)))
                    continue
                coverage.append(dict(month=m,coin=c,status='ok'))
                b[c],r[c],q[c]=bars,rates,quotes
            paused={s for s in range(5) if (prior_bound(history[s]) or 0)<0}
        else:
            start,b,r,q=data(roots,basket,m)
            d={int(x['score']):int(x['paused']) for x in decisions if x['month']==m}
            if set(d)!=set(range(5)):
                raise ValueError('decisions')
            paused={s for s in d if d[s]}
        timestamp,eth,_,_=extra(roots[3],'ETH',m)
        if timestamp!=start or len(eth)!=len(b['BTC']):
            raise ValueError('ETH misaligned')
        events=signals(b,r,q,start,m,basket)
        for i in range(97,len(eth)):
            orders={}
            for c,x in events.get(i,{}).items():
                if permit('pause',x,paused):
                    coin=ret(b[c],i)
                    ref=ret(eth,i)
                    orders[c]=dict(week=x['week'],**flags(coin,x['btc'],ref))
                    last=max((j for j in r[c] if j<i),default=None)
                    inputs[start,i,c]=dict(basket=basket,coin=c,t=x['t'],coin_return=coin,
                        btc=x['btc'],eth=ref,vol=x['vol'],turnover=x['turnover'],funding=r[c].get(last))
            for (k,f),a in accounts.items():
                if not orders and not a.open:
                    continue
                candidates={c:x for c,x in orders.items() if x.get(k,True)}
                a.step(start,i,b,r,candidates,eth)
                if (k,f)==('pause',7):
                    for c,p in a.open.items():
                        if p.key[1]==i:
                            inputs[p.key]['amount']=p.amount
        if any(a.open for a in accounts.values()):
            raise ValueError('month edge')
        for batch in events.values():
            for x in batch.values():
                if not x['conflict']:
                    history[x['score']].append((x['week'],x['net']))
    entries=[dict(**inputs[key],net=net) for key,net in accounts['pause',7].done.items()]
    weekly=[]
    with (ROOT/'m1460/weekly.csv').open() as src:
        for x in csv.DictReader(src):
            w=x['week']
            if basket=='extra':
                if x['basket']!='old' or w<'2025-01':
                    continue
            elif x['basket']!=basket:
                continue
            vals={k+str(f):round(a.weeks.get(w,0),6) for (k,f),a in accounts.items()}
            if basket!='extra':
                for k in ('pause7','pause14','switch7','switch14'):
                    if abs(float(x[k])-vals[k])>.0000011:
                        raise ValueError((basket,w,k,x[k],vals[k]))
            weekly.append(dict(basket=basket,week=w,**vals))
    result=[]
    for (k,f),a in accounts.items():
        v=[a.weeks.get(x['week'],0) for x in weekly]
        net=sum(v)
        if (len(v)!=(101 if basket=='extra' else 206) or len(a.done)!=a.count['trades']
            or abs(net-sum(a.done.values()))>1e-5 or abs(net-a.cash+4000)>1e-5):
            raise ValueError(('ledger',basket,len(v)))
        ref='switch' if k=='quality' else 'pause'
        base=accounts[ref,f]
        delta=[z-base.weeks.get(x['week'],0) for z,x in zip(v,weekly)]
        lo,hi=intervals(delta) if f==7 and k!='pause' else (None,None)
        result.append(dict(basket=basket,rule=k,bp=f,trades=len(a.done),net=round(net,2),
            dd_pct=round(a.dd_pct,2),ex5=round(sum(sorted(v)[:-5]),2),
            switches=a.count['switches'],ref=ref,missed=len(base.done.keys()-a.done.keys()),
            added=len(a.done.keys()-base.done.keys()),delta=round(sum(delta),2),p05=lo,p95=hi))
    return weekly,result,entries,coverage


if __name__=='__main__':
    runs=[run(list(map(Path,sys.argv[1:])),k) for k in ('extra','old','new')]
    for i,name in enumerate(('weekly','results','entries','coverage')):
        write(name,[row for run_rows in runs for row in run_rows[i]])

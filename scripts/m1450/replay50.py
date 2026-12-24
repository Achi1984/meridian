"""Offline-only comparison for #2432. All data paths are local archives."""
from collections import defaultdict
import csv
from datetime import datetime,timezone
from math import isclose
from pathlib import Path
from statistics import stdev
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1445'))
from walk import data,signals,permit,Replay,EARLY,LATE,BAR,write

RULES=('pause','green','avoid','ema','breakout')


def trend(b):
    fast=slow=b[0][3]
    next_allowed={'ema':97,'breakout':97}
    for i in range(2,len(b)-32):
        prev=fast-slow
        x=b[i-1][3]
        fast+=(x-fast)*2/21
        slow+=(x-slow)*2/51
        if i>=next_allowed['ema'] and prev<=0 and fast>slow:
            yield 'ema',i
            next_allowed['ema']=i+32
        if i>=next_allowed['breakout'] and x>max(v[1] for v in b[i-21:i-1]):
            yield 'breakout',i
            next_allowed['breakout']=i+32


def classify(btc,p,n):
    if n<=0 or not 0<=p<=n:
        raise ValueError('breadth')
    if btc>0 and 2*p>=n:
        return 'green'
    return 'red' if btc<=0 and 2*p<n else 'neutral'


def monday(start,b,last,phases):
    for i in range(95,len(b['BTC']),96):
        dt=datetime.fromtimestamp((start+(i+1)*BAR)/1000,timezone.utc)
        if dt.weekday()!=0:
            continue
        prices={c:bars[i][3] for c,bars in b.items()}
        if last:
            coins=(prices.keys() & last.keys())-{'BTC'}
            p=sum(prices[c]>last[c] for c in coins)
            btc=prices['BTC']/last['BTC']-1
            phases[dt.strftime('%G-%V')]=dict(phase=classify(btc,p,len(coins)),
                btc=btc,positive=p,total=len(coins))
        last.clear()
        last.update(prices)


class Ledger(Replay):
    def __init__(self,bps):
        super().__init__('long',bps)
        self.closed=[]

    def track(self,start,i,b,r,orders):
        pending={}
        for c,(j,amt,side,paid) in self.open.items():
            value=amt*b[c][i][0]/b[c][j][0]
            pending[c]=(j,value-amt-paid-value*r[c].get(i,0)-self.fee*(amt+value))
        self.step(start,i,b,r,orders)
        for c,(j,pnl) in pending.items():
            if c not in self.open or self.open[c][0]!=j:
                self.closed.append(pnl)


def read(name):
    with (ROOT/'m1445'/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def replay(roots,basket):
    accounts={(k,f):Ledger(f) for k in RULES for f in (7,14)}
    last,phases={},{}
    decisions=[x for x in read('decisions') if x['basket']==basket]
    for m in ['2022-12']+[s for s in EARLY+LATE if s>='2023-01']:
        start,b,r,q=data(roots,basket,m)
        monday(start,b,last,phases)
        if m=='2022-12':
            continue
        d={int(x['score']):int(x['paused']) for x in decisions if x['month']==m}
        if set(d)!=set(range(5)):
            raise ValueError('missing decision')
        paused={s for s in d if d[s]}
        orders={k:defaultdict(dict) for k in RULES}
        for i,batch in signals(b,r,q,start,m,basket).items():
            for c,x in batch.items():
                if permit('pause',x,paused):
                    color=phases[x['week']]['phase']
                    orders['pause'][i][c]=True
                    if color=='green':
                        orders['green'][i][c]=True
                    if color!='red':
                        orders['avoid'][i][c]=True
        for c in q:
            for k,i in trend(b[c]):
                orders[k][i][c]=True
        for (k,f),a in accounts.items():
            for i in range(97,len(b['BTC'])):
                if i in orders[k] or a.open:
                    a.track(start,i,b,r,orders[k].get(i,{}))
            if a.open:
                raise ValueError('month boundary')
    weeks=[]
    for row in read('weekly'):
        if row['basket']!=basket:
            continue
        w=row['week']
        values={k+str(f):round(a.weeks.get(w,0),6) for (k,f),a in accounts.items()}
        for name in ('pause7','pause14'):
            if float(row[name])!=values[name]:
                raise ValueError((basket,w,name))
        weeks.append(dict(basket=basket,week=w,**phases[w],**values))
    if len(set(x['week'] for x in weeks))!=206:
        raise ValueError('calendar')
    summary=[]
    for (k,f),a in accounts.items():
        v=[a.weeks.get(x['week'],0) for x in weeks]
        net=sum(v)
        if (len(a.closed)!=a.count['trades'] or not isclose(net,sum(a.closed),abs_tol=.00001)
                or not isclose(net,a.cash-4000,abs_tol=.00001)):
            raise ValueError('pnl')
        scale=50/stdev(v)
        summary.append(dict(basket=basket,rule=k,bp=f,trades=len(a.closed),net=round(net,2),
            dd_pct=round(a.dd_pct,2),ex5weeks=round(sum(sorted(v)[:-5]),2),
            ex5trades=round(sum(sorted(a.closed)[:-5]),2),weekly_sd=round(stdev(v),2),
            normalized=round(scale*net,2),wins=sum(x>0 for x in v),losses=sum(x<0 for x in v),
            top5_share=round(100*sum(sorted(v)[-5:])/sum(x for x in v if x>0),2)))
    return weeks,summary


if __name__=='__main__':
    runs=[replay(list(map(Path,sys.argv[1:])),k) for k in ('old','new')]
    for i,name in enumerate(('weekly','results')):
        write(name,runs[0][i]+runs[1][i])

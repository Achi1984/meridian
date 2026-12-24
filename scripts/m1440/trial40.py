"""Offline-only replay for #2426. No clocks, order endpoints, or services."""
from collections import defaultdict,Counter
from statistics import median
from pathlib import Path
import sys
from data40 import load,EARLY,LATE,NEW,OLD
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1430'))
from replay30 import triggers,Replay,write
from check1440.reference import block

PAPER=('base','half','veto')
RULES=PAPER+('regime','prior','either')


def flags(i,warnings,btc):
    now=i in warnings
    lag=any(i-j in warnings for j in range(1,5))
    last,prior=btc[i-1][3],btc[i-97][3]
    regime=now and last<prior
    if block(now,last,prior)!=regime:
        raise ValueError('reference mismatch')
    return dict(base=False,half=now,veto=now,regime=regime,prior=lag,either=now or lag)


def longs(b,btc):
    i=97
    while i+32<len(b):
        o,h,l,x,v=b[i-1]
        if (h>=1.02*b[i-4][0] and x<o and x<=.995*h and
                v>=1.5*median(row[4] for row in b[i-97:i-1])):
            if btc[i-1][3]>=btc[i-5][3] and x>l+.25*(h-l):
                yield i
            i+=32
        else:
            i+=1


class Desk:
    def __init__(self,rules,bps):
        self.accounts={(rule,bp):Replay('scaled_long' if rule=='half' else 'long',bp)
                       for rule in rules for bp in bps}
        self.signals=Counter()
        self.blocks=Counter()
        self.trades=Counter()

    def month(self,m,start,b,r,signals):
        year=int(m[:4])
        for i in range(97,len(b['BTC'])):
            row=signals.get(i,{})
            self.signals[year]+=len(row)
            for key,acct in self.accounts.items():
                if not row and not acct.open:
                    continue
                rule,bp=key
                orders={c:not f[rule] for c,f in row.items() if rule=='half' or not f[rule]}
                self.blocks[key,year]+=sum(f[rule] for f in row.values())
                before=acct.count['trades']
                acct.step(start,i,b,r,orders)
                self.trades[key,year]+=acct.count['trades']-before
        if any(a.open for a in self.accounts.values()):
            raise ValueError('open month end')

    def report(self,period):
        for key,a in self.accounts.items():
            rule,bp=key
            if abs(a.cash-4000-sum(a.weeks.values()))>1e-6:
                raise ValueError('settlement mismatch')
            for year in ['all',*sorted(self.signals)]:
                years=list(self.signals) if year=='all' else [year]
                weeks=a.weeks if year=='all' else a.by_year[year]
                net=sum(weeks.values())
                yield dict(sample=period,rule=rule,bps=bp,year=year,
                    signals=sum(self.signals[y] for y in years),
                    affected=sum(self.blocks[key,y] for y in years),
                    trades=sum(self.trades[key,y] for y in years),net=round(net,2),
                    dd_pct=round(a.dd_pct,2) if year=='all' else None,
                    ex5=round(net-sum(sorted(weeks.values(),reverse=True)[:5]),2) if len(weeks)>5 else None)


def run(root,early=False,paper=False,other=None):
    months,coins=(EARLY,NEW) if early else (LATE,OLD)
    if other is not None:
        coins=OLD if early else NEW
    desk=Desk(PAPER if paper else RULES,(7,) if paper else (7,14))
    coverage=[]
    for m in months:
        bars,rates={},{}
        start,bars['BTC'],_,_=load(root,'BTC',m)
        signals=defaultdict(dict)
        for c in coins:
            try:
                _,b,r,q=load(other if other is not None else root,c,m)
            except (FileNotFoundError,ValueError) as err:
                if not early and other is None:
                    raise
                coverage.append(dict(month=m,coin=c,status='missing' if isinstance(err,FileNotFoundError) else str(err)))
                continue
            bars[c],rates[c]=b,r
            warnings=set(triggers(b,q))
            batch=list(longs(b,bars['BTC']))
            if other is not None and any(None in [r.get(j,0) for j in range(i+1,i+33)] for i in batch):
                coverage.append(dict(month=m,coin=c,status='unclear settlement'))
                continue
            for i in batch:
                if any(r.get(j,0) is None for j in range(i+1,i+33)):
                    raise ValueError('unclear settlement')
                signals[i][c]=flags(i,warnings,bars['BTC'])
            coverage.append(dict(month=m,coin=c,status='ok'))
        desk.month(m,start,bars,rates,signals)
    data=list(desk.report('earlier' if early else 'original'))
    if other is not None:
        for row in data:
            row['sample']='early_original_coins' if early else 'recent_new_coins'
    elif not early:
        known={x['rule']:(x['trades'],x['net']) for x in data if x['year']=='all' and x['bps']==7}
        if any(known[k]!=v for k,v in dict(base=(575,919.66),half=(575,1149.66),veto=(429,1523.44)).items()):
            raise ValueError('baseline drift')
    return data,coverage


if __name__=='__main__':
    original,_=run(Path(sys.argv[1]))
    earlier,coverage=run(Path(sys.argv[2]),early=True)
    write('results',original+earlier)
    write('coverage',coverage)

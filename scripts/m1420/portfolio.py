"""Portfolio replay #2414. Public USD-M archives, offline only.

python portfolio.py ../raw15 from scripts/m1420. Start 5000 per variant.
Reserve 100% entry notional plus fees. Size limited to free cash. No borrowing,
liquidation model, intrabar marks or compounding beyond fixed notional cap.
MTM at each 15m open after fees and funding, before and after new entries.
"""
import csv
from collections import defaultdict, Counter
from datetime import datetime, timezone
from math import sqrt, log, isfinite
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from study import BAR, COINS, MONTHS, load, net, scan, rows

START = 5000.
RULES = (('Meridian','fixed'),('Meridian','scaled'),
         ('Donchian20','scaled'),('SMA20_50','scaled'))


def size(returns, quote):
    """Realized daily volatility = root sum of 96 squared 15m log returns."""
    if len(returns)!=96 or not isfinite(quote) or quote<0:
        raise ValueError('liquidity')
    vol=sqrt(sum(r*r for r in returns))
    if not isfinite(vol):
        raise ValueError('returns')
    return min(1000.,50/vol if vol else 1000.,.01*quote)


def changes(b,i):
    if i<97:
        raise ValueError('history')
    return [log(b[j][3]/b[j-1][3]) for j in range(i-96,i)]


def veto(a,b):
    # Pearson correlation. Undefined correlations are blocked.
    ma,mb=sum(a)/len(a),sum(b)/len(b)
    va=sum((x-ma)**2 for x in a)
    vb=sum((x-mb)**2 for x in b)
    return va*vb<=0 or sum((x-ma)*(y-mb) for x,y in zip(a,b))>=.8*sqrt(va*vb)


def benchmarks(b):
    # Close breaks preceding 20 highs, or 20 SMA crosses above 50 SMA.
    next_d=next_s=97
    close=[x[3] for x in b]
    def up(i):
        return 5*sum(close[i-20:i])>2*sum(close[i-50:i])
    prior=up(96)
    for i in range(97,len(b)-32):
        if i>=next_d and close[i-1]>max(row[1] for row in b[i-21:i-1]):
            yield 'Donchian20',i
            next_d=i+32
        now=up(i)
        if i>=next_s and now and not prior:
            yield 'SMA20_50',i
            next_s=i+32
        prior=now


class Account:
    def __init__(self,rule,sizing,bps):
        self.rule,self.sizing,self.bps=rule,sizing,bps
        self.fee=bps/10000
        self.cash=self.peak=START
        self.dd=self.dd_pct=self.notional=0.
        self.open={}
        self.count=Counter()
        self.weeks=defaultdict(float)
        self.year=defaultdict(float)

    def mark(self,value):
        self.peak=max(value,self.peak)
        self.dd=max(self.dd,self.peak-value)
        self.dd_pct=max(self.dd_pct,100*(1-value/self.peak))

    def step(self,start,i,bars,rates,quotes,candidates):
        gross=0.
        for c,(j,amount) in list(self.open.items()):
            b,r=bars[c],rates[c]
            value=amount*b[i][0]/b[j][0]
            if r.get(i,0) is None:
                raise ValueError("ambiguous funding during trade")
            self.cash-=value*r.get(i,0)
            if i-j==32 or (i-j==16 and b[i-1][3]<=max(b[j][0],b[i-5][3])):
                self.cash+=value*(1-self.fee)
                pnl=net(b,r,j,i-j,self.fee)*amount/1000
                dt=datetime.fromtimestamp((start+j*BAR)/1000,timezone.utc)
                self.weeks[dt.strftime('%G-%V')]+=pnl
                self.year[dt.year]+=pnl
                del self.open[c]
            else:
                gross+=value
        self.mark(self.cash+gross*(1-self.fee))
        for c in sorted(candidates):
            self.count['signals']+=1
            if len(self.open)>=5 or self.cash<=1e-8:
                self.count['capacity']+=1
                continue
            returns=changes(bars[c],i)
            if c in self.open or any(veto(returns,changes(bars[d],i)) for d in self.open):
                self.count['correlation']+=1
                continue
            target=1000. if self.sizing=='fixed' else size(returns,sum(quotes[c][i-4:i]))
            amount=min(target,self.cash/(1+self.fee))
            if amount<=1e-8:
                self.count['capacity']+=1
                continue
            self.count['clipped']+=int(amount<target)
            self.cash-=amount*(1+self.fee)
            self.open[c]=(i,amount)
            gross+=amount
            self.notional+=amount
            self.count['trades']+=1
        self.mark(self.cash+gross*(1-self.fee))

    def summary(self):
        total=self.cash-START
        if self.open or abs(sum(self.weeks.values())-total)>1e-6:
            raise ValueError('settlement mismatch')
        out=dict(strategy=self.rule,size=self.sizing,bps=self.bps)
        for k in ('signals','trades','correlation','capacity','clipped'):
            out[k]=self.count[k]
        out.update(avg_size=self.notional/max(1,self.count['trades']),net=total,
                   pnl2025=self.year[2025],pnl2026=self.year[2026],
                   dd=self.dd,dd_pct=self.dd_pct,
                   ex5=total-sum(sorted(self.weeks.values(),reverse=True)[:5]))
        return {k:round(v,2) if isinstance(v,float) else v for k,v in out.items()}


def run(root,subsets=None):
    accepted=defaultdict(list)
    for x in scan(root):
        if x['accept']:
            t=int(datetime.fromisoformat(x['entry']).timestamp()*1000)
            accepted[x['entry'][:7]].append((t,x['coin']))
    accounts=[Account(*rule,bps) for bps in (7,14) for rule in RULES]
    if subsets:
        accounts.extend(Account(name,'fixed',bps) for bps in (7,14) for name in subsets)
    for m in MONTHS:
        bars,rates,quotes={},{},{}
        signals=defaultdict(list)
        for c in COINS:
            start,bars[c],rates[c]=load(root,c,m)
            quotes[c]=[float(row[7]) for row in rows(root,c,m,'15m')]
            for key in benchmarks(bars[c]):
                signals[key].append(c)
        for t,c in accepted[m]:
            signals['Meridian',(t-start)//BAR].append(c)
            for name,keys in (subsets or {}).items():
                if (c,t//1000) in keys:
                    signals[name,(t-start)//BAR].append(c)
        for i in range(97,len(bars[c])):
            for a in accounts:
                candidates=signals.get((a.rule,i),())
                if a.open or candidates:
                    a.step(start,i,bars,rates,quotes,candidates)
        if any(a.open for a in accounts):
            raise ValueError('unsettled month')
    return [a.summary() for a in accounts]


if __name__=='__main__':
    data=run(Path(sys.argv[1]))
    with open('portfolio.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

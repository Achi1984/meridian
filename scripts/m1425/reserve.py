"""M14.23/25, #2417. 1,000 segregated from 5,000 USDT, four slots.
Trading cash covers initial notional and entry fee. Mark positions with signed
funding and a closing fee at 15m opens. No intrabar liquidation or lot model.
"""
import csv
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'m1420'))
from portfolio import Account, changes, veto, BAR, COINS, MONTHS, load, START

RESERVE = 1000.
RULES = ('long', 'short', 'scaled_long', 'switch')


def policy(rule, offensive):
    if rule not in RULES or type(offensive) is not bool:
        raise ValueError('invalid regime or policy')
    side = -1 if rule=='short' or (rule=='switch' and not offensive) else 1
    size = 500. if rule=='scaled_long' and not offensive else 1000.
    return side, size


class Replay(Account):
    def __init__(self,rule,bps):
        super().__init__(rule,'500/1000' if rule=='scaled_long' else '1000',bps)
        self.cash -= RESERVE
        self.sides=Counter()
        self.by_year=defaultdict(Counter)

    def step(self,start,i,bars,rates,candidates):
        marked=0.
        for c,(j,amount,side,paid) in list(self.open.items()):
            b=bars[c]
            value=amount*b[i][0]/b[j][0]
            rate=rates[c].get(i,0)
            if rate is None:
                raise ValueError('funding gap')
            paid+=side*value*rate
            collateral=amount+side*(value-amount)-paid-self.fee*value
            if collateral<=0:
                raise ValueError('nonpositive marked collateral')
            if i-j==32 or (i-j==16 and (side*(b[i-1][3]-b[j][0])<=0 or
                                        side*(b[i-1][3]-b[i-5][3])<=0)):
                self.cash+=collateral
                pnl=side*(value-amount)-paid-self.fee*(amount+value)
                dt=datetime.fromtimestamp((start+j*BAR)/1000,timezone.utc)
                week=dt.strftime('%G-%V')
                self.weeks[week]+=pnl
                self.year[dt.year]+=pnl
                self.by_year[dt.year][week]+=pnl
                self.sides[side]+=pnl
                del self.open[c]
            else:
                self.open[c]=(j,amount,side,paid)
                marked+=collateral
        self.mark(RESERVE+self.cash+marked)
        for c in sorted(candidates):
            self.count['signals']+=1
            if len(self.open)>=4 or self.cash<=1e-8:
                self.count['capacity']+=1
                continue
            returns=changes(bars[c],i)
            if c in self.open or any(veto(returns,changes(bars[d],i)) for d in self.open):
                self.count['correlation']+=1
                continue
            side,target=policy(self.rule,candidates[c])
            amount=min(target,self.cash/(1+self.fee))
            self.count['clipped']+=int(amount<target)
            self.cash-=amount*(1+self.fee)
            self.open[c]=(i,amount,side,0.)
            marked+=amount*(1-self.fee)
            self.notional+=amount
            self.count['trades']+=1
            self.count[side]+=1
        self.mark(RESERVE+self.cash+marked)

    def summary(self):
        # Account.summary expects the full balance, including idle capital.
        self.cash+=RESERVE
        try:
            row=super().summary()
        finally:
            self.cash-=RESERVE
        row.update(longs=self.count[1],shorts=self.count[-1],
                   long_net=round(self.sides[1],2),short_net=round(self.sides[-1],2))
        for y in (2025,2026):
            row['ex5_'+str(y)]=round(self.year[y]-sum(sorted(self.by_year[y].values(),reverse=True)[:5]),2)
        return row


def read(path):
    groups=defaultdict(list)
    with path.open() as f:
        for x in csv.DictReader(f):
            c,t,off=x['coin'],int(x['t']),x['off']
            if c not in COINS or not 1735689600<=t<1796083200 or t%900 or off not in ('','0','1'):
                raise ValueError('out of scope')
            m=datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m')
            groups[m].append((c,t,off))
    with (ROOT/'m1420/targets.csv').open() as f:
        expected=Counter((c,int(t)) for c,t in csv.reader(f))
    if Counter((c,t) for group in groups.values() for c,t,_ in group)!=expected:
        raise ValueError('event coverage')
    return groups


def run(root,path):
    groups=read(path)
    accounts=[Replay(rule,bps) for bps in (7,14) for rule in RULES]
    for m in MONTHS:
        bars,rates={},{}
        signals=defaultdict(dict)
        for c in COINS:
            start,bars[c],rates[c]=load(root,c,m)
        for c,t,off in groups[m]:
            i=(t*1000-start)//BAR
            if not 97<=i<len(bars[c])-32:
                raise ValueError('monthly edge')
            if off:
                signals[i][c]=off=='1'
        for i in range(97,len(bars[COINS[0]])):
            for a in accounts:
                if a.open or i in signals:
                    a.step(start,i,bars,rates,signals.get(i,{}))
        if any(a.open for a in accounts):
            raise ValueError('open at month end')
    return [a.summary() for a in accounts]


if __name__=='__main__':
    data=run(Path(sys.argv[1]),Path(sys.argv[2]))
    with open('reserve.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

"""RE16–20 public trend rules adapted to spot, UTC. No tuning or order calls."""
from collections import defaultdict
import csv
from datetime import datetime,timezone
from math import fsum,isfinite
from pathlib import Path
from statistics import median
import sys

from history import guard
import panel205

DAY = 86400000
START = 1672531200000
END = 1796083200000
STEP = 900000
BLOCK = 16*STEP
RULES = ('sma50_200','momentum12','hold')


def when(ts):
    guard(ts)
    return datetime.fromtimestamp(ts/1000,timezone.utc)


def price(x):
    if not isfinite(x) or x<=0:
        raise ValueError('invalid price')
    return float(x)


def decide(bars,ts,rule):
    """Use only the last 4h close of each completed UTC day."""
    day = when(ts)
    if ts%DAY or rule not in RULES or not START<=ts<END:
        raise ValueError('signal')
    if rule=='hold':
        return True
    if rule=='momentum12':
        if day.day!=1:
            return None
        old = int(day.replace(year=day.year-1).timestamp())*1000
        return price(bars[ts-BLOCK][3])>price(bars[old-BLOCK][3])
    window = [price(bars[ts-BLOCK-i*DAY][3]) for i in range(200)]
    return 4*fsum(window[:50])>fsum(window)


def weekly_ex5(ledger):
    groups=defaultdict(list)
    for t,pnl in ledger:
        groups[when(t).isocalendar()[:2]].append(pnl)
    ordered=sorted(fsum(v) for v in groups.values())
    return len(ordered),fsum(ordered[:-5]) if len(ordered)>5 else None


def drawdown(values):
    high=1000.
    worst=0.
    for v in values:
        high=max(high,v)
        worst=max(worst,1-v/high)
    return 100*worst


def account(bars,opens,rule,bp):
    """Full cash investment at each entry. No borrowing, no funding."""
    guard(END)
    if bp not in (7,14):
        raise ValueError('cost')
    fee=bp/10000
    cash=1000.
    qty=0.
    trades=[]
    holds=[]
    gross=[]
    costs=[]
    realized=[]
    marked=[]
    previous=1000.
    final=END-STEP
    forced=False
    for ts in range(START,END,DAY):
        want=decide(bars,ts,rule)
        t=ts+STEP
        if want and not qty:
            x=price(opens[t])
            entry=t
            budget=cash
            qty=budget/(x*(1+fee))
            cash=0.
        forced=bool(ts==END-DAY and qty and want is not False)
        if qty and (want is False or forced):
            exit_ms=final if forced else t
            y=price(opens[exit_ms])
            cash=qty*y*(1-fee)
            raw=qty*(y-x)
            paid=qty*(x+y)*fee
            if abs(cash-budget-(raw-paid))>1.e-7:
                raise ValueError('ledger')
            gross.append(raw)
            costs.append(paid)
            realized.append(cash)
            holds.append((exit_ms-entry)/DAY)
            trades.append((exit_ms,cash-budget))
            qty=0.
        # Mark at UTC day-end. Final day includes the 23:45 liquidation.
        mark=cash if not qty else qty*price(bars[ts+DAY-BLOCK][3])
        marked.append((ts+DAY-1,mark-previous))
        previous=mark
    if qty or abs(fsum(p for _,p in trades)-(cash-1000))>1.e-7:
        raise ValueError('incomplete')
    n,ex=weekly_ex5(trades)
    _,mtex=weekly_ex5(marked)
    eq=[]
    balance=1000.
    for _,change in marked:
        balance+=change
        eq.append(balance)
    return dict(rule=rule,bp=bp,closed=len(trades),wins=sum(p>0 for _,p in trades),
                forced_exit=forced,median_days=median(holds) if holds else None,
                gross=fsum(gross),fees=fsum(costs),net=cash-1000,
                closed_dd_pct=drawdown(realized),exit_weeks=n,closed_ex5=ex,
                daily_dd_pct=drawdown(eq),marked_ex5=mtex)


def run(root):
    guard(END)
    for symbol in ('BTC','ETH'):
        bars,opens=panel205.build(root,symbol)
        for rule in RULES:
            for bp in (7,14):
                r=account(bars,opens,rule,bp)
                yield dict(symbol=symbol,**{k:round(v,6) if type(v) is float else v for k,v in r.items()})


if __name__=='__main__':
    data=list(run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp')))
    with Path(__file__).with_name('external205.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)

"""M19.216–220. Monday BTC/ETH matched entry notionals. Local replay only."""
from bisect import bisect_right
import csv
from datetime import datetime, timezone
from math import fsum, isclose
from pathlib import Path
import sys

from external210 import ERAS, END, EARLY, SYMBOLS, DAY, STEP, perp
from history import guard
import panel205
from weeks import summarize

WEEK=7*DAY


def iso(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()


def replay(spot,futures,rates,start,stop,bp,positive):
    guard(stop)
    if not EARLY<=start<stop<=END or start%DAY or stop%DAY or bp not in (7,14):
        raise ValueError('scope')
    fee=bp/10000
    stamps=sorted(rates)
    equity=1000.
    trades=[]
    first=start+(-datetime.fromtimestamp(start/1000,timezone.utc).weekday())%7*DAY+STEP
    for entry in range(first,stop-WEEK,WEEK):
        exit_ts=entry+WEEK
        left=bisect_right(stamps,entry)
        if not left or stamps[left-1]!=entry-STEP:
            raise ValueError('missing Monday funding')
        signal=stamps[left-1]
        if positive and rates[signal]<=0:
            continue
        events=stamps[left:bisect_right(stamps,exit_ts)]
        if not events or events[-1]<exit_ts-STEP:
            raise ValueError('missing final funding')
        s0,s1=spot[entry],spot[exit_ts]
        p0,p1=futures[entry],futures[exit_ts]
        leg=min(1000,equity)/(2*(1+fee))
        qs,qp=leg/s0,leg/p0
        spot_pnl=qs*(s1-s0)
        short_pnl=qp*(p0-p1)
        basis=qp*((p0-s0)-(p1-s1))
        residual=(qs-qp)*(s1-s0)
        if not isclose(basis+residual,spot_pnl+short_pnl,abs_tol=1e-9):
            raise ArithmeticError('basis reconciliation')
        funding=qp*fsum(futures[t]*rates[t] for t in events)
        fees=fee*(2*leg+qs*s1+qp*p1)
        net=spot_pnl+short_pnl+funding-fees
        trades.append(dict(entry_ms=entry,exit_ms=exit_ts,entry_utc=iso(entry),exit_utc=iso(exit_ts),
                           signal_ms=signal,last_rate=rates[signal],settlements=len(events),
                           equity_before=equity,leg=leg,spot_in=s0,spot_out=s1,perp_in=p0,perp_out=p1,
                           spot_pnl=spot_pnl,short_pnl=short_pnl,basis=basis,residual=residual,
                           funding=funding,fees=fees,net=net,equity_after=equity+net))
        equity+=net
        if equity<=0:
            raise ArithmeticError('insolvent')
    return trades


def stats(rows):
    report=summarize([(r['exit_ms'],r['net']) for r in rows],set())
    sums={k:fsum(r[k] for r in rows) for k in ('spot_pnl','short_pnl','basis','residual','funding','fees')}
    return dict(n=len(rows),win_weeks=sum(r['net']>0 for r in rows),**sums,
                net=report['total'],ex5=report['own'],realized_dd_pct=report['dd_pct'])


def main(root):
    guard(END)
    totals,details=[],[]
    for symbol in SYMBOLS:
        _,spot=panel205.build(root,symbol)
        _,futures,rates=perp(root,symbol)
        for era,start,stop in ERAS:
            for bp in (7,14):
                for positive in (False,True):
                    config=dict(symbol=symbol,era=era,bp=bp,rule='positive' if positive else 'calendar')
                    rows=replay(spot,futures,rates,start,stop,bp,positive)
                    totals.append(dict(**config,**stats(rows)))
                    details.extend(dict(**config,**r) for r in rows)
    for name,rows in [('carry220.csv',totals),('carrytrades220.csv',details)]:
        with open(name,'w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else '/tmp'))

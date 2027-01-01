"""QT01, offline simulation only. Python 3.11+. No keys, network or exchange API."""
import argparse
import csv
import json
import math
import sqlite3
from datetime import date
from pathlib import Path
from statistics import stdev

VERSION='QT01-1'
START=1000.
COST={'base':.001,'stress':.0025}


def target(prices):
    if len(prices)<64:
        return None
    x=prices[-64:]
    if not all(math.isfinite(v) and v>0 for v in x):
        raise ValueError('invalid close')
    vol=stdev(b/a-1 for a,b in zip(x,x[1:]))*math.sqrt(252)
    if not math.isfinite(vol):
        raise ValueError('invalid volatility')
    return min(1.,.05/vol) if vol else 1.


def rebalance(cash,units,price,weight,fee):
    if not all(math.isfinite(v) for v in (cash,units,price,weight,fee)) or not (
            cash>=0 and units>=0 and price>0 and 0<=weight<=1 and 0<=fee<1):
        raise ValueError('invalid allocation')
    marked=units*price
    gap=weight*(cash+marked)-marked
    turnover=gap/(1+weight*math.copysign(fee,gap))
    charge=abs(turnover)*fee
    cash-=turnover+charge
    units=(marked+turnover)/price
    if not all(math.isfinite(v) for v in (cash,units,charge)) or min(cash,units)<-1e-8:
        raise ValueError('short or leveraged')
    return max(0.,cash),max(0.,units),charge


def replay(calendar,bars,cost,liquidate=False):
    """Calendar is independent and known in advance. Use only a completed prefix."""
    fee=COST[cost]
    if not bars or len(calendar)<len(bars) or (not liquidate and len(calendar)==len(bars)):
        raise ValueError('supply the calendar through at least the next session')
    if calendar!=sorted(set(calendar)) or any(d.weekday()>4 for d in calendar):
        raise ValueError('expected ordered weekday sessions')
    cash,units,peak=START,0.,START
    prices=[]
    events=[]
    due=signal=None
    for i,(day,price) in enumerate(bars):
        if day!=calendar[i] or not math.isfinite(price) or price<=0:
            raise ValueError('missing, duplicate, out-of-order or invalid close')
        final=liquidate and i==len(bars)-1
        goal=0. if final else due
        old=units
        charge=0.
        if goal is not None:
            cash,units,charge=rebalance(cash,units,price,goal,fee)
        equity=cash+units*price
        if not math.isfinite(equity) or equity<=0:
            raise ValueError('invalid marked equity')
        peak=max(peak,equity)
        prices.append(price)
        month_end=not final and day.month!=calendar[i+1].month
        pending=target(prices) if month_end else None
        events.append(dict(date=day.isoformat(),close=price,signal_date=None if final else signal,
            executed_weight=goal,trade_units=units-old,fee=charge,cash=cash,units=units,
            equity=equity,drawdown=1-equity/peak,next_weight=pending,
            next_session=None if final else calendar[i+1].isoformat(),liquidation=final))
        due=pending
        signal=day.isoformat() if due is not None else None
    return events


def summary(events):
    active=next((i for i,x in enumerate(events) if x['signal_date']),None)
    last=events[-1]
    result=dict(end=last['date'],equity=last['equity'],cash=last['cash'],units=last['units'],
                fees=math.fsum(x['fee'] for x in events),max_dd_pct=100*max(x['drawdown'] for x in events),
                trades=sum(abs(x['trade_units'])>1e-12 for x in events),
                next_weight=last['next_weight'],next_session=last['next_session'],
                start=None,cagr_pct=None,annual_vol_pct=None)
    if active is not None:
        start=events[active]['date']
        days=(date.fromisoformat(last['date'])-date.fromisoformat(start)).days
        returns=[b['equity']/a['equity']-1 for a,b in zip(events[active:],events[active+1:])]
        result['start']=start
        if days>=365:
            result['cagr_pct']=100*((last['equity']/START)**(365.2425/days)-1)
        if len(returns)>=2:
            result['annual_vol_pct']=100*stdev(returns)*math.sqrt(252)
    return result


def journal(db,identity,events):
    """One immutable simulation per database. Refuse silent revisions and truncation."""
    packed=[json.dumps(x,sort_keys=True,allow_nan=False) for x in events]
    conn=sqlite3.connect(db)
    try:
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('CREATE TABLE IF NOT EXISTS qt01_meta(id INTEGER PRIMARY KEY, config TEXT)')
            conn.execute('CREATE TABLE IF NOT EXISTS qt01_events(day TEXT PRIMARY KEY, payload TEXT)')
            conn.execute('INSERT OR IGNORE INTO qt01_meta VALUES(1,?)',(identity,))
            if conn.execute('SELECT config FROM qt01_meta WHERE id=1').fetchone()!=(identity,):
                raise ValueError('different strategy or instrument, use a separate journal')
            prev=list(conn.execute('SELECT day,payload FROM qt01_events ORDER BY day'))
            rows=[(e['date'],p) for e,p in zip(events,packed)]
            if prev!=rows[:len(prev)]:
                raise ValueError('historical revision, shortened input or closed journal')
            conn.executemany('INSERT INTO qt01_events VALUES(?,?)',rows[len(prev):])
        return len(rows)-len(prev)
    finally:
        conn.close()


def forward(events,freeze):
    """Report only changes after the frozen closing mark, retaining holdings."""
    i=next((i for i,e in enumerate(events) if e['date']==freeze),None)
    if i is None or not any(e['signal_date'] for e in events[:i+1]):
        raise ValueError('freeze must be a completed active session')
    initial=peak=events[i]['equity']
    dd=0.
    for e in events[i+1:]:
        peak=max(peak,e['equity'])
        dd=max(dd,1-e['equity']/peak)
    n=len(events)-1-i
    return dict(sessions=n,return_pct=100*(events[-1]['equity']/initial-1) if n else None,
                max_dd_pct=100*dd if n else None,fees=sum(e['fee'] for e in events[i+1:]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calendar',type=Path,help='one expected ISO session date per line')
    parser.add_argument('bars',type=Path,help='CSV columns date,symbol,close,final')
    parser.add_argument('database',type=Path)
    parser.add_argument('--symbol',required=True)
    parser.add_argument('--kind',choices=['instrument','model','synthetic'],required=True)
    parser.add_argument('--cost',choices=COST,required=True)
    parser.add_argument('--liquidate',action='store_true',help='terminal historical sale, no resume')
    parser.add_argument('--freeze',required=True,help='fixed evaluation anchor YYYY-MM-DD')
    parser.add_argument('--as-of',required=True,type=date.fromisoformat,help='last completed session')
    args=parser.parse_args()
    cal=[date.fromisoformat(x) for x in args.calendar.read_text().splitlines()]
    with args.bars.open() as f:
        rows=list(csv.DictReader(f))
    if not args.symbol.strip() or any(r['symbol']!=args.symbol or r['final']!='1' for r in rows):
        raise ValueError('wrong symbol or unfinished session')
    bars=[(date.fromisoformat(r['date']),float(r['close'])) for r in rows]
    if not bars or bars[-1][0]!=args.as_of:
        raise ValueError('stale input or bars beyond cutoff')
    events=replay(cal,bars,args.cost,args.liquidate)
    post=forward(events,args.freeze)
    cfg=dict(freeze=args.freeze,version=VERSION,symbol=args.symbol,kind=args.kind,cost=args.cost,terminal=args.liquidate)
    inserted=journal(args.database,json.dumps(cfg,sort_keys=True),events)
    print(json.dumps(dict(forward=post,simulation_only=True,**cfg,new_rows=inserted,**summary(events)),indent=2))


if __name__=='__main__':
    main()

"""Exploratory research only. No account or order interface. See #2261."""
import json
import math
from pathlib import Path
import time

GROUPS = {'crypto': 'BTC-USD ETH-USD', 'gold': 'GLD', 'stocks': 'AAPL AXP BA CAT',
          'etf': 'SPY QQQ EWG EWJ EWY XLB XLE XLF XLI XLK XLP XLU XLV XLY'}
MODES = ('hold', 'static', 'dynamic')


def allocations(bars):
    """Target known by open i. Last signal is from close i-2."""
    state = 1.
    prior = 0
    targets = [state]*len(bars)
    for i in range(201,len(bars)):
        avg = math.fsum(b[2] for b in bars[i-201:i-1])/200
        close = bars[i-2][2]
        side = 1 if close > 1.02*avg else -1 if close < .98*avg else 0
        if side and side == prior:
            state = 1. if side > 0 else .25
        prior = side
        targets[i] = state
    return targets


def rebalance(value, invested, target, rate):
    # invested + trade = target * (value - abs(trade)*rate)
    gap = target*value-invested
    return gap/(1+math.copysign(target*rate,gap))


def replay(bars, targets, year, mode, rate):
    indexes = [i for i,b in enumerate(bars) if year <= int(b[0][:4]) < year+4]
    if not indexes or indexes[0] < 202:
        raise ValueError('short warmup')
    cash = peak = previous = 1000.
    qty = turnover = dd = 0.
    last = None
    changes = low_days = 0
    pnl = [0.,0.]
    for i in indexes:
        day,op,close = bars[i]
        weak = targets[i] == .25
        low_days += weak
        target = {'dynamic':targets[i], 'static':.60, 'hold':1.}[mode]
        if target != last:
            delta = rebalance(cash+qty*op,qty*op,target,rate)
            qty += delta/op
            cash -= delta+abs(delta)*rate
            turnover += abs(delta)
            changes += int(last is not None)
            last = target
            if cash < -1e-7 or qty < -1e-7:
                raise ArithmeticError('invalid exposure')
        nav = cash+qty*close*(1-rate)
        peak = max(peak,nav)
        dd = max(dd,100*(1-nav/peak))
        # Group by session regime, including the preceding overnight gap.
        before = previous
        pnl[int(weak)] += nav-before
        previous = nav
    turnover += qty*close
    return dict(year=year,mode=mode,net=nav-1000,dd=dd,turnover=turnover,
                cost=turnover*rate,changes=changes,weak_days=low_days,days=len(indexes),
                weak_session_pnl=pnl[1],other_session_pnl=pnl[0],
                first=bars[indexes[0]][0],last=day)


def checked(rows, calendar):
    if not rows or rows[0][0] not in calendar or [b[0] for b in rows]!=calendar[calendar.index(rows[0][0]):]:
        raise ValueError('incomplete calendar')
    if not all(math.isfinite(p) and p>0 for _,o,c in rows for p in (o,c)):
        raise ValueError('bad price')
    return rows


def fetch(symbol,calendar):
    import yfinance as yf
    for attempt in range(3):
        try:
            frame = yf.Ticker(symbol).history(start='2016-01-01',end='2026-01-01',
                auto_adjust=True,actions=False,raise_errors=True)
            rows = [(stamp.date().isoformat(),float(row.Open),float(row.Close))
                    for stamp,row in frame.iterrows()]
            return checked(rows,calendar)
        except Exception:
            if attempt==2:
                raise
            time.sleep(3)


def main():
    import exchange_calendars as xc
    import pandas as pd
    ny = xc.get_calendar('XNYS',start='2015-01-01',end='2026-01-01')
    us = ny.sessions_in_range('2016-01-01','2025-12-31').strftime('%Y-%m-%d').tolist()
    daily = pd.date_range('2016-01-01','2025-12-31').strftime('%Y-%m-%d').tolist()
    inputs,results,missing = {},[],[]
    for group,names in GROUPS.items():
        crypto = group=='crypto'
        bps = (10,5,10) if crypto else (2,4,4)
        for symbol in names.split():
            try:
                bars = inputs[symbol] = fetch(symbol,daily if crypto else us)
            except Exception as exc:
                missing.append(symbol)
                print('MISSING',symbol,str(exc)[:120])
                continue
            targets = allocations(bars)
            print('COVERAGE',symbol,bars[0][0],bars[-1][0],len(bars))
            for year in (2018,2022):
                if sum(int(b[0][:4])<year for b in bars)<202:
                    print('SHORT_WARMUP',symbol,year)
                    continue
                for mode in MODES:
                    for mult in (1,2):
                        v = replay(bars,targets,year,mode,sum(bps)*mult/10000)
                        v.update(symbol=symbol,group=group,mult=mult)
                        for k,bp in zip(('commission','spread','slippage'),bps):
                            v[k] = v['turnover']*bp*mult/10000
                        results.append(v)
    for name,obj in [('inputs',inputs),('results',results)]:
        Path(name+'.json').write_text(json.dumps(obj,allow_nan=False))
    print('ROWS',len(results))
    if missing or len(results)<len(inputs)*12-6:
        raise ValueError('incomplete coverage')


if __name__=='__main__':
    main()

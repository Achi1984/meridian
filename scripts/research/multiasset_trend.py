"""One USD 1,000 research account per policy. Prices model reinvested distributions."""
import json
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from zoneinfo import ZoneInfo

SYMBOLS = ('SPY', 'GLD', 'SLV')
NY = ZoneInfo('America/New_York')
START = date(2025, 12, 1)
FORWARD = date(2026, 12, 7)
END = date(2027, 1, 8)
LOOKBACK = 20
COST = .001  # Model each buy or sale at ten basis points, including friction.


def prices(chart, symbol, sessions):
    meta = chart['meta']
    if (meta['symbol'] != symbol or meta['currency'] != 'USD'
            or meta['exchangeTimezoneName'] != 'America/New_York'):
        raise ValueError(f'{symbol}: unexpected instrument')
    quotes = chart['indicators']['quote'][0]
    adjusted = chart['indicators']['adjclose'][0]['adjclose']
    wanted = set(sessions)
    rows = {}
    for ts, op, cl, adj in zip(chart['timestamp'], quotes['open'], quotes['close'],
                               adjusted, strict=True):
        day = datetime.fromtimestamp(ts, NY).date()
        if day not in wanted:
            continue
        if day in rows or not all(isinstance(v, (int, float)) and isfinite(v) and v > 0
                                  for v in (op, cl, adj)):
            raise ValueError(f'{symbol}: invalid session {day}')
        rows[day] = op*(adj/cl), adj
    if set(rows) != wanted:
        raise ValueError(f'{symbol}: missing sessions {sorted(wanted-set(rows))}')
    return rows


def replay(market, sessions, start, end, policy, cost=COST):
    # Each policy divides its single account into three fixed cash sleeves at inception.
    cash = {s: 1000/len(SYMBOLS) for s in SYMBOLS}
    units = dict.fromkeys(SYMBOLS, 0.)
    fills = []
    peak = 1000.
    drawdown = fees = 0.
    equity = 1000.
    days = 0
    for i, d in enumerate(sessions):
        if not start <= d <= end:
            continue
        if i < LOOKBACK:
            raise ValueError('incomplete signal warmup')
        days += 1
        for s in SYMBOLS:
            op, _ = market[s][d]
            past = [market[s][x][1] for x in sessions[i-LOOKBACK:i]]
            enter = policy == 'hold' or (policy == 'trend' and past[-1] > sum(past)/LOOKBACK)
            if enter and not units[s]:
                value = cash[s]/(1+cost)
                units[s], cash[s] = value/op, 0.
                side = 'buy'
            elif not enter and units[s]:
                value = units[s]*op
                cash[s], units[s] = value*(1-cost), 0.
                side = 'sell'
            else:
                continue
            fees += value*cost
            fills.append(dict(symbol=s, side=side, signalSession=str(sessions[i-1]),
                              modeledOpenSession=str(d), notionalUsd=value))
        # Mark at modeled liquidation value, including the remaining exit charge.
        equity = sum(cash[s]+units[s]*market[s][d][1]*(1-cost) for s in SYMBOLS)
        peak = max(peak, equity)
        drawdown = max(drawdown, 1-equity/peak)
    return dict(sessions=days, netLiquidationUsd=round(equity, 4), netPnlUsd=round(equity-1000, 4),
                maxCloseDrawdownPct=round(drawdown*100, 4), modeledPaidCostsUsd=round(fees, 4),
                fills=fills)


def report(now):
    import pandas_market_calendars as mcal
    from intermarket_context import fetch_chart
    # Hold a full additional calendar day before accepting a provider's daily bar.
    through = min(END, now.astimezone(NY).date()-timedelta(days=1))
    schedule = mcal.get_calendar('NYSE').schedule(START-timedelta(days=45), through)
    sessions = [s.date() for s in schedule.index]
    market = {s: prices(fetch_chart(s, interval='1d', span='2y'), s, sessions) for s in SYMBOLS}
    result = dict(mode='daily adjusted-price paper replay', source='Yahoo Finance',
                  through=str(sessions[-1]), feeAndSlippagePerSide=COST, lookback=LOOKBACK,
                  equitySymbols=SYMBOLS, forwardStart=str(FORWARD), forwardEnd=str(END))
    for label, start, end in [('historical', START, FORWARD-timedelta(days=1)),
                              ('forward', FORWARD, END)]:
        result[label] = {p: replay(market, sessions, start, end, p)
                         for p in ('trend', 'hold', 'cash')}
        result[label]['trendDoubleCosts'] = replay(market, sessions, start, end, 'trend', COST*2)
    return result


if __name__ == '__main__':
    print(json.dumps(report(datetime.now(timezone.utc)), allow_nan=False))

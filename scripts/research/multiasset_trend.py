"""One USD 1,000 research account per policy. Prices model reinvested distributions."""
import json
from statistics import stdev
from datetime import date, datetime, timedelta, timezone
from math import isfinite, sqrt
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


def replay(market, sessions, start, end, policy, cost=COST, *, entry_fraction=1., vol_cap=None):
    if not 0 < entry_fraction <= 1:
        raise ValueError('invalid entry fraction')
    # Each policy divides its single account into three fixed cash sleeves at inception.
    cash = {s: 1000/len(SYMBOLS) for s in SYMBOLS}
    units = dict.fromkeys(SYMBOLS, 0.)
    fills = []
    entry_debits = {}
    losses = []
    peak = 1000.
    peak_values = cash.copy()
    peak_session = None  # The initial peak is pre-trade starting capital.
    worst_interval = None
    drawdown = fees = 0.
    equity = 1000.
    days = 0
    exposure_sum = peak_exposure = 0.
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
                fraction = entry_fraction
                if vol_cap is not None:
                    if i < LOOKBACK+1 or vol_cap <= 0:
                        raise ValueError('invalid volatility target or warmup')
                    previous = market[s][sessions[i-LOOKBACK-1]][1]
                    returns = [curr/prior-1 for curr, prior in zip(past, [previous]+past[:-1])]
                    volatility = stdev(returns)*sqrt(252)
                    if volatility:
                        fraction = min(fraction, vol_cap/volatility)
                debit = cash[s]*fraction
                value = debit/(1+cost)
                units[s], cash[s] = value/op, cash[s]-debit
                entry_debits[s] = (d, debit)
                side = 'buy'
            elif not enter and units[s]:
                value = units[s]*op
                proceeds = value*(1-cost)
                cash[s], units[s] = cash[s]+proceeds, 0.
                entered, debit = entry_debits.pop(s)
                if proceeds < debit:
                    losses.append(dict(symbol=s, entrySession=str(entered), exitSession=str(d),
                                       netPnlUsd=proceeds-debit))
                side = 'sell'
            else:
                continue
            fees += value*cost
            fills.append(dict(symbol=s, side=side, signalSession=str(sessions[i-1]),
                              modeledOpenSession=str(d), notionalUsd=value))
        # Mark at modeled liquidation value, including the remaining exit charge.
        values = {s: cash[s]+units[s]*market[s][d][1]*(1-cost) for s in SYMBOLS}
        equity = sum(values.values())
        exposure = sum(units[s]*market[s][d][1]*(1-cost) for s in SYMBOLS)/equity
        exposure_sum += exposure
        peak_exposure = max(peak_exposure, exposure)
        if equity >= peak:
            peak, peak_values, peak_session = equity, values, str(d)
        decline = 1-equity/peak
        if decline > drawdown:
            drawdown = decline
            worst_interval = dict(peakSession=peak_session, troughSession=str(d),
                                  peakUsd=peak, troughUsd=equity,
                                  changeUsdBySymbol={s: values[s]-peak_values[s] for s in SYMBOLS})
    largest = sorted(losses, key=lambda x: x['netPnlUsd'])[:5]
    largest.sort(key=lambda x: (x['entrySession'], x['exitSession'], x['symbol']))
    return dict(sessions=days, netLiquidationUsd=round(equity, 4), netPnlUsd=round(equity-1000, 4),
                maxCloseDrawdownPct=round(drawdown*100, 4), modeledPaidCostsUsd=round(fees, 4),
                meanCloseExposurePct=round(100*exposure_sum/days, 4) if days else None,
                peakCloseExposurePct=round(100*peak_exposure, 4) if days else None,
                fills=fills, worstDrawdownInterval=worst_interval,
                largestClosedLossesByEntry=largest)


def scorecard(forward, sessions, now):
    days = [d for d in sessions if FORWARD <= d <= END]
    accounts = {}
    for key in ('trendVolCapped', 'holdVolCapped'):
        ledger = forward[key]
        if ledger['sessions'] != len(days):
            raise ValueError('forward account session count does not match the paired calendar')
        accounts[key] = {field: ledger[field] for field in
                         ('netLiquidationUsd', 'netPnlUsd', 'maxCloseDrawdownPct')}
    gap = round(accounts['trendVolCapped']['netPnlUsd'] - accounts['holdVolCapped']['netPnlUsd'], 4)
    status = 'pending' if not days else ('completed' if days[-1] == END else 'in_progress')
    leader = None
    if days:
        leader = 'tie' if gap == 0 else ('trendVolCapped' if gap > 0 else 'holdVolCapped')
    return dict(status=status, generatedAt=now.astimezone(timezone.utc).isoformat(),
                marketDataThrough=str(sessions[-1]), pairedSessions=len(days),
                firstPairedSession=str(days[0]) if days else None,
                lastPairedSession=str(days[-1]) if days else None,
                scheduledForwardStart=str(FORWARD), scheduledForwardEnd=str(END),
                mode='Recomputed from completed daily bars; all opening fills are modeled.',
                startUsdPerPolicy=1000, symbols=SYMBOLS, accounts=accounts,
                trendMinusHoldUsd=gap if days else None, leader=leader)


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
                  sleeveEntryAnnualVolTarget=.15, equitySymbols=SYMBOLS, forwardStart=str(FORWARD), forwardEnd=str(END))
    for label, start, end in [('historical', START, FORWARD-timedelta(days=1)),
                              ('forward', FORWARD, END)]:
        result[label] = {p: replay(market, sessions, start, end, p)
                         for p in ('trend', 'hold', 'cash')}
        for policy in ('trend', 'hold'):
            result[label][policy+'HalfEntry'] = replay(market, sessions, start, end, policy,
                                                       entry_fraction=.5)
            result[label][policy+'VolCapped'] = replay(market, sessions, start, end, policy,
                                                       vol_cap=.15)
        result[label]['trendDoubleCosts'] = replay(market, sessions, start, end, 'trend', COST*2)
    result['forwardScorecard'] = scorecard(result['forward'], sessions, now)
    return result


if __name__ == '__main__':
    print(json.dumps(report(datetime.now(timezone.utc)), allow_nan=False))

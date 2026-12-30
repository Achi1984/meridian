"""Frozen BTC perpetual regime gate. Matched OHLC replay, no venue orders."""
import json
import sys
import time
from collections import Counter
from math import fsum, isclose
from pathlib import Path

import btc_transition_windows as transitions
from btc_compound_paper import FEE, HOUR, SLIP, SYMBOL, account, funding, series, setup, step

DAY = 24 * HOUR
HISTORY_END = 1796515200000       # 2026-12-06 00:00 UTC
HISTORY_START = HISTORY_END - 60 * DAY
FORWARD_START = HISTORY_END + 10 * HOUR
FORWARD_END = FORWARD_START + 28 * DAY
POLICIES = ('hybrid', 'longOnly', 'shortOnly', 'ungated')
VERSION = 'btc-regime-hybrid-dec06-v1'


def regime(bars, t):
    close = bars[t-HOUR][3]
    fast = fsum(bars[t-i*HOUR][3] for i in range(1, 7*24+1)) / (7*24)
    slow = fsum(bars[t-i*HOUR][3] for i in range(1, 30*24+1)) / (30*24)
    if fast > 1.01*slow and close > slow:
        direction = 1
    elif fast < .99*slow and close < slow:
        direction = -1
    else:
        direction = 0
    return dict(direction=direction, signalAt=t, priorClose=close, fast=fast, slow=slow)


def ledger():
    return dict(position=None, compound=account(), fixed=account(), trades=[], sign=0)


def flatten(bot, bars, t, rate):
    """Regime changed by decision time. Pay funding on pre-existing exposure."""
    p, sign = bot['position'], bot['sign']
    opening = bars[t][0]
    fill = opening * (1-sign*SLIP)
    funding_unit = p['fundingPerBTC'] - sign*opening*rate
    trade = dict(entryBar=p['at'], exitBar=t, entry=p['entry'], exit=fill,
                 fees={}, funding={}, net={}, exitReason='regimeAtOpen')
    for k, qty in p['qty'].items():
        a = bot[k]
        fees = qty*FEE*(p['entry']+fill)
        cashflow = qty*funding_unit
        net = qty*sign*(fill-p['entry'])-fees+cashflow
        a['balance'] += net
        a['equity'] = a['balance']
        a['peak'] = max(a['peak'], a['equity'])
        a['drawdown'] = max(a['drawdown'], 1-a['equity']/a['peak'])
        a['closed'] += 1
        trade['fees'][k], trade['funding'][k], trade['net'][k] = fees, cashflow, net
    bot['trades'].append(trade)
    bot['position'] = None


def advance(bot, policy, bars, t, direction, rate, signals):
    sign = bot['sign']
    if bot['position'] and policy == 'hybrid' and sign != direction:
        flatten(bot, bars, t, rate)
        bot['trades'][-1]['side'] = sign
        bot['sign'] = 0
        return  # at most one action at an opening; next opportunity next hour
    if not bot['position']:
        allowed = {'hybrid': (direction,), 'longOnly': (1,), 'shortOnly': (-1,),
                   'ungated': (1, -1)}[policy]
        sign = next((s for s in allowed if s in signals), 0)
        if not sign:
            return
    before = len(bot['trades'])
    # Rates without a settlement receipt contribute zero in this ledger model;
    # summary publishes receipt-based estimates separately from pre-funding PnL.
    step(bot, bars, t, sign, rate)
    if len(bot['trades']) > before:
        bot['trades'][-1].update(side=sign, exitReason='stop')
    bot['sign'] = sign if bot['position'] else 0


def summary(bot):
    trades = bot['trades']
    a = bot['compound']
    settled = fsum(tr['funding']['compound'] for tr in trades)
    p = bot['position']
    open_funding = p['qty']['compound']*p['fundingPerBTC'] if p else 0.
    return dict(balance=a['balance'], equity=a['equity'], closed=a['closed'],
                realizedNetBeforeFunding=a['balance']-1000-settled,
                equityBeforeFunding=a['equity']-settled-open_funding,
                modeledSettledFunding=settled, modeledOpenFunding=open_funding,
                closedFees=fsum(tr['fees']['compound'] for tr in trades),
                maxDrawdown=a['drawdown'], openSide=bot['sign'],
                closedLong=sum(tr['side']==1 for tr in trades),
                closedShort=sum(tr['side']==-1 for tr in trades),
                bySideNetBeforeFunding={label: fsum(tr['net']['compound']-tr['funding']['compound']
                                                    for tr in trades if tr['side']==sign)
                                        for label,sign in (('long',1),('short',-1))},
                regimeExits=sum(tr['exitReason']=='regimeAtOpen' for tr in trades))


def replay(bars, rates, start, end, *, prior=None, keep_books=False):
    first = prior['through'] if prior else start
    if not start <= first <= end:
        raise ValueError('invalid study cursor')
    books = prior['ledgers'] if prior else {k: ledger() for k in POLICIES}
    windows = (prior or {}).get('transitions') or transitions.new_study(first)
    counts = Counter()
    if prior:
        counts.update({side: prior['regimeHours'][key] for side,key in
                       ((1, 'bull'), (-1, 'bear'), (0, 'neutral'))})
    for t in range(first, end, HOUR):
        side = regime(bars, t)['direction']
        counts[side] += 1
        transitions.start_if_switched(windows, t, side, books)
        signals = [s for s in (1, -1) if setup(bars, t, s)[0] is not None]
        for k, book in books.items():
            advance(book, k, bars, t, side, rates.get(t, 0.), signals)
        transitions.mark(windows, t+HOUR, books)
    results = {k: summary(v) for k, v in books.items()}
    report = dict(start=start, through=end, regimeAtClose=regime(bars, end),
                regimeHours=dict(bull=counts[1], bear=counts[-1], neutral=counts[0]),
                settlementCount=(prior['settlementCount'] if prior else 0)
                                + sum(first <= ts < end for ts in rates),
                accounts=results, transitions=transitions.report(windows, end in (HISTORY_END, FORWARD_END)))
    if keep_books:
        report['ledgers'] = books
    else:
        report['hybridTrades'] = books['hybrid']['trades']
    return report


def build(previous, now):
    if previous and previous.get('version') != VERSION:
        raise ValueError('incompatible study')
    end = min(now//HOUR*HOUR, FORWARD_END)
    historical = previous.get('historical')
    old_forward = previous.get('forward')
    start = (old_forward['through'] if old_forward else FORWARD_START) if historical else HISTORY_START
    need_history = not historical or 'transitions' not in historical
    if need_history:
        start = min(start, HISTORY_START)
    bars = series(min(start, end)-30*DAY, end)
    rates = funding(start, end) if start < end else {}
    if need_history:
        rebuilt = replay(bars, rates, HISTORY_START, HISTORY_END)
        if historical:
            # Add attributed windows only if the replay agrees with the published
            # study. Preserve its frozen accounts, trades and endpoint.
            agrees = all(isclose(value, rebuilt['accounts'][arm][key], abs_tol=1e-8, rel_tol=0)
                         for arm in POLICIES for key,value in historical['accounts'][arm].items()
                         if key in ('equity', 'balance', 'closed', 'closedLong', 'closedShort',
                                    'maxDrawdown', 'openSide'))
            if not agrees or rebuilt['hybridTrades'] != historical['hybridTrades']:
                raise ValueError('transition replay differs from archived study')
            historical['transitions'] = rebuilt['transitions']
        else:
            historical = rebuilt
    forward = (replay(bars, rates, FORWARD_START, end, prior=old_forward, keep_books=True)
               if end >= FORWARD_START else None)
    return dict(version=VERSION, asOf=now, instrument=SYMBOL, current=regime(bars, end),
                phase='scheduled' if forward is None else 'final' if end==FORWARD_END else 'forward',
                forwardStart=FORWARD_START, forwardEnd=FORWARD_END, historical=historical, forward=forward,
                basis='Modeled hourly candle fills; 5bp fee and 3bp slip each side. '
                      'Funding uses public OKX realized-rate history times hour-open notional. '
                      'Missing receipts cannot prove zero and settlement mark prices are not observed.')


if __name__ == '__main__':
    path = Path(sys.argv[1])
    prior = json.loads(path.read_text()) if path.exists() else {}
    result = build(prior, int(time.time()*1000))
    path.write_text(json.dumps(result, allow_nan=False, indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('phase','current','asOf')}))

"""V12.159. Historical Short with the V12.148 model and hourly net equity.

The caller verifies settlement intervals from exchange receipts before slicing
the archive. Cadence changes are valid. A zero for a non-settlement hour is
not an imputed receipt. No new entries on a stop bar. Marks reserve exit costs.
"""
from math import fsum, isclose
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab150 import short

HOUR = short.HOUR
MODES = short.MODES


def _check_panel(rates, first, end):
    times = []
    for t, rate in rates.items():
        if first <= t < end:
            if type(t) != int or t % HOUR or not short._number(rate) or abs(rate) >= 1:
                raise ValueError('invalid short funding')
            times.append(t)
    times.sort()
    if (not times or times[0]-first >= 8*HOUR or end-times[-1] > 8*HOUR or
            any(b-a not in (HOUR, 2*HOUR, 4*HOUR, 8*HOUR) for a,b in zip(times,times[1:]))):
        raise ValueError('short funding gap')


def run(bars, rates, start, end):
    if (type(start) != int or type(end) != int or start >= end or
            start % HOUR or end % HOUR):
        raise ValueError('expected complete UTC hours')
    first = start-short.model.WARMUP*HOUR
    history = short._hourly(bars, first, end)
    _check_panel(rates, first, end)
    bot = short.model.cohort(start)['bots']['Short']
    curves = {k: [] for k in MODES}
    trades = {k: [] for k in MODES}
    for t in range(start, end, HOUR):
        held = bot['position']
        opened = short.model.step(bot, history, t, -1, rates.get(t, 0.))
        for k in MODES:
            curves[k].append(bot[k]['equity']-1000.)
        position = held or opened
        closed = bot['position'] is None
        if not position or (not closed and t+HOUR != end):
            continue
        entry = history[position['at']][0]
        exit_price = max(history[t][0],position['stop']) if closed else history[t][3]
        for k in MODES:
            trades[k].append(short._trade(position,k,entry,exit_price,t+HOUR,closed))
    result = {}
    for k in MODES:
        account = bot[k]
        totals = {key: fsum(trade[key] for trade in trades[k])
                  for key in ('net','stress','fees','slippage','funding')}
        if not isclose(totals['net'],curves[k][-1],abs_tol=1e-8,rel_tol=0):
            raise ValueError('short trade ledger does not match model equity')
        top = sorted((trade['net'] for trade in trades[k] if trade['closed'] and trade['net']>0),
                     reverse=True)[:3]
        result[k] = dict(**totals, closed=account['closed'], open=int(bot['position'] is not None),
                         realized=account['balance']-1000., dd=account['drawdown']*100,
                         top3=top, without3=totals['net']-fsum(top), curve=curves[k])
    return result

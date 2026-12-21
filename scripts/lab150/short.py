"""V12.148. Apply the original BTC Short rules to one verified USDT-swap panel.

No exchange access. The caller supplies verified funding receipts and closed
15-minute candles. Each run starts flat. Sizes are continuous base units as
in the source model, not exchange-rounded orders. Stress reuses the same
entry/exit decisions, raw prices and sizes, including the final exit reserve.
"""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research'))
import btc_compound_paper as model

HOUR = model.HOUR
BAR = HOUR // 4
MODES = ('compound', 'fixed')


def _number(x):
    return type(x) in (float, int) and math.isfinite(x)


def _hourly(bars, first, end):
    result = {}
    batch = []
    cursor = first
    for b in bars:
        t = b['time']
        if not first <= t < end:
            continue
        prices = b['open'], b['high'], b['low'], b['close']
        if (type(t) is not int or t != cursor or not all(map(_number, prices))
                or not 0 < prices[2] <= min(prices[0], prices[3])
                <= max(prices[0], prices[3]) <= prices[1]):
            raise ValueError('invalid or noncontiguous 15-minute candle')
        batch.append(prices)
        cursor += BAR
        if len(batch) == 4:
            result[cursor-HOUR] = (batch[0][0], max(x[1] for x in batch),
                                   min(x[2] for x in batch), batch[-1][3])
            batch.clear()
    if cursor != end:
        raise ValueError('incomplete hourly panel')
    return result


def _check_rates(rates, first, end):
    times = set()
    for t, rate in rates.items():
        if first <= t < end:
            if type(t) is not int or t % HOUR or not _number(rate) or abs(rate) >= 1:
                raise ValueError('invalid realized funding')
            times.add(t)
    for hours in (8, 4, 2, 1):
        step = HOUR * hours
        if times == set(range(first + (-first) % step, end, step)):
            return
    raise ValueError('incomplete or changing settlement schedule')


def _trade(p, mode, raw_entry, raw_exit, exit_ms, closed):
    qty = p['qty'][mode]
    funding = qty*p['fundingPerBTC']  # Signed cash flow for a short.
    entry = raw_entry*(1-model.SLIP)
    exit_price = raw_exit*(1+model.SLIP)
    fees = qty*(entry+exit_price)*model.FEE
    slippage = qty*(raw_entry+raw_exit)*model.SLIP
    net = qty*(entry-exit_price)-fees+funding
    a = raw_entry*(1-2*model.SLIP)
    b = raw_exit*(1+2*model.SLIP)
    stress = qty*(a-b)-qty*(a+b)*2*model.FEE+funding
    return dict(entry_ms=p['at'], end_ms=exit_ms, closed=closed, qty=qty,
                entry=entry, exit_or_mark=exit_price, net=net, fees=fees,
                slippage=slippage, funding=funding, stress=stress)


def replay(bars, rates, start, end):
    if (type(start) is not int or type(end) is not int or start >= end
            or start % HOUR or end % HOUR):
        raise ValueError('expected complete UTC hours')
    first = start-model.WARMUP*HOUR
    history = _hourly(bars, first, end)
    _check_rates(rates, first, end)
    bot = model.cohort(start)['bots']['Short']
    diagnostics = {k: [] for k in MODES}
    for t in range(start, end, HOUR):
        held = bot['position']
        opened = model.step(bot, history, t, -1, rates.get(t, 0.))
        p = held or opened
        if p is None:
            continue
        closed = bot['position'] is None
        if not closed and t+HOUR != end:
            continue
        raw_exit = max(history[t][0], p['stop']) if closed else history[t][3]
        for mode in MODES:
            trade = _trade(p, mode, history[p['at']][0], raw_exit, t+HOUR, closed)
            diagnostics[mode].append(trade)
    result = {}
    for mode in MODES:
        account = bot[mode]
        trades = diagnostics[mode]
        sums = {field: math.fsum(x[field] for x in trades)
                for field in ('net','stress','fees','slippage','funding')}
        if not math.isclose(sums['net'],account['equity']-1000,abs_tol=1e-8,rel_tol=0):
            raise ValueError('original Short equity mismatch')
        result[mode] = dict(**sums, closed=account['closed'], open=int(bot['position'] is not None),
                            dd=account['drawdown']*100, realized=account['balance']-1000,
                            signals=len(trades), trades=trades)
    return result

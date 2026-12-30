"""Isolated BTC 15m research. Input is a sequence of fully closed UTC bars.

time and vote keys denote bar OPEN in milliseconds. One first breach per
direction per prior 4h level. Reclaim on breach bar or next two closes.
Entry at next open, stop one model tick past extreme, adverse fills first
on ambiguous bars. No re-entry on an exit bar. Marks include exit friction.
"""
from collections import Counter
from math import isfinite

if __package__:
    from .risk import allow
else:
    from risk import allow

BAR = 900_000
DAY = 96 * BAR
VARIANTS = ('LS01', 'LS02', 'LS03', 'LS04', 'LS05', 'LS06')


def _number(x):
    return type(x) in (float, int) and isfinite(x)


def _check(bars):
    previous = None
    for b in bars:
        t = b['time']
        if (type(t) is not int or t < 0 or t % BAR or b.get('closed', True) is not True
                or b.get('confirm', '1') not in ('1', 1)
                or (previous is not None and t != previous + BAR)):
            raise ValueError('expected closed, consecutive UTC 15m bars')
        o, h, low, c, v = (b[k] for k in ('open', 'high', 'low', 'close', 'volume'))
        if not (all(map(_number, (o, h, low, c, v))) and v >= 0
                and 0 < low <= min(o, c) <= max(o, c) <= h):
            raise ValueError('invalid OHLCV')
        previous = t


def _signals(bars, variant):
    """Emit candidates at confirmation close. No reading subsequent bars."""
    ema = None
    levels, pending = {}, {}
    for i, b in enumerate(bars):
        c = b['close']
        ema = c if ema is None else ema + (c - ema) * 2 / 201
        if b['time'] % (16 * BAR) == 0 and i >= 16:
            prev = bars[i-16:i]
            levels = {1: min(p['low'] for p in prev)}
            if variant != 'LS01':
                levels[-1] = max(p['high'] for p in prev)
        hits = []
        for side, extreme in ((1, b['low']), (-1, b['high'])):
            if side not in pending and side in levels and side * (extreme - levels[side]) < 0:
                pending[side] = i, levels.pop(side), extreme
            if side not in pending:
                continue
            start, level, old = pending[side]
            extreme = side * min(side * extreme, side * old)
            if side * (c - level) > 0:
                hits.append((side, extreme))
                del pending[side]
            elif i - start >= 2:
                del pending[side]
            else:
                pending[side] = start, level, extreme
        signal = hits[0] if len(hits) == 1 else None
        if signal and variant == 'LS03' and (i < 199 or signal[0] * (c - ema) <= 0):
            signal = None
        if signal and variant == 'LS04' and (
                i < 20 or b['volume'] * 20 <= sum(p['volume'] for p in bars[i-20:i])):
            signal = None
        yield signal


def run(bars, variant, costs, votes=None):
    """Funding is None for spot proxies or {UTC ms: signed rate} at 8h intervals.

    Spot shorts are hypothetical, without borrow. LS06 requires a frozen
    boolean verdict for each actionable signal. Never manufacture AI votes.
    """
    if variant not in VARIANTS:
        raise ValueError('unsupported variant')
    _check(bars)
    fee, slip, tick = costs['fee_bps'], costs['slip_bps'], costs.get('tick', 0.1)
    if not (_number(fee) and _number(slip) and 0 <= fee < 10000 and 0 <= slip < 10000
            and _number(tick) and tick > 0):
        raise ValueError('invalid costs')
    fee, slip = fee / 10000, slip / 10000
    funding = costs['funding']
    if funding is not None and not isinstance(funding, dict):
        raise ValueError('expected funding schedule')
    cash = peak = mark = day_start = week_start = 1000.
    trades, rejected = [], Counter()
    drawdown = remaining = 0.
    pending = None
    status = 'ok' if bars else 'insufficient_data'
    if variant == 'LS06' and not votes:
        status = 'unavailable'
    for i, (b, candidate) in enumerate(zip(bars, _signals(bars, variant))):
        t, o = b['time'], b['open']
        if t % DAY == 0:
            day_start = mark
            if (t // DAY + 3) % 7 == 0:  # 1970-01-01 was Thursday
                week_start = mark
        if remaining and funding is not None and t % (32 * BAR) == 0:
            rate = funding.get(t)
            if not _number(rate):
                raise ValueError('missing funding for held position')
            paid = side * remaining * o * rate
            cash -= paid
            trade['funding'] += paid
        if pending:
            side, extreme = pending
            pending = None
            stop = extreme - side * tick
            entry = o * (1 + side * slip)
            distance = side * (entry - stop)
            if stop <= 0 or side * (o - stop) <= 0 or entry + side * 3 * distance <= 0:
                rejected['gap_or_invalid_stop'] += 1
            elif cash > 0:
                stop_fill = stop * (1 - side * slip)
                loss = side * (entry - stop_fill) + (entry + stop_fill) * fee
                budget = cash * .00499999999999  # round below exact 0.5% cap
                size = min(budget / loss, cash / (entry * (1 + fee)))
                state = dict(equity=cash, day_start=day_start, week_start=week_start,
                             peak=peak, open_risk=0., group_risk={'BTC': 0.},
                             stopped=costs.get('stopped', False))
                ok, reason = allow(state, dict(action='entry', group='BTC',
                                               risk=min(budget, size * loss)))
                if ok:
                    before = cash
                    remaining = size
                    regime = 'unknown'
                    if i >= 97:
                        change = bars[i-1]['close'] / bars[i-97]['close'] - 1
                        regime = 'up' if change > .01 else 'down' if change < -.01 else 'flat'
                    trade = dict(regime=regime, entry_time=t, signal_time=t-BAR, side=side, entry=entry,
                                 stop=stop, fees=size*entry*fee, funding=0., size=size)
                    cash -= trade['fees']
                    targets = [1, 3] if variant == 'LS05' else [2]
                else:
                    rejected[reason] += 1
        if remaining:
            worst, best = (b['low'], b['high']) if side == 1 else (b['high'], b['low'])
            stopped = side * (worst - stop) <= 0
            while remaining:
                target = entry + side * distance * targets[0]
                if stopped:
                    price = side * min(side * stop, side * o)
                    qty = remaining
                elif side * (best - target) >= 0:
                    price = target
                    targets.pop(0)
                    qty = remaining / 2 if targets else remaining
                else:
                    break
                fill = price * (1 - side * slip)
                cash += qty * (side * (fill - entry) - fill * fee)
                trade['fees'] += qty * fill * fee
                remaining -= qty
                if not remaining:
                    trade.update(exit_time=t+BAR, net=cash-before,
                                 reason='stop' if stopped else 'target')
                    trades.append(trade)
        elif candidate:
            if variant != 'LS06' or (votes or {}).get(t) is True:
                pending = candidate
            elif (votes or {}).get(t) is False:
                rejected['veto'] += 1
            else:
                rejected['missing_vote'] += 1
                status = 'unavailable'
        mark = cash
        if remaining:
            fill = b['close'] * (1 - side * slip)
            mark += remaining * (side * (fill - entry) - fill * fee)
        peak = max(peak, mark)
        drawdown = max(drawdown, 1 - mark / peak)
    return dict(variant=variant, status=status, trades=trades, equity=mark,
                open=int(bool(remaining)), drawdown=drawdown, rejected=dict(rejected),
                spot_short_proxy=funding is None and variant != 'LS01')

"""LS09 development replay. No book, queue or partial-fill information.

Treat the next open as a conservative post-only crossing proxy, expire at
that bar's close, and simulate a full fill only on strict trade-through.
On the fill bar only stops execute. Entry time denotes the bar's opening
timestamp, not the unknown instant of the hypothetical passive fill.
"""
from collections import Counter
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR

from attribution import permits
from risk import allow
from sweep import BAR, DAY, _check, _number, _signals


def _limit(close, tick, side):
    step = Decimal(str(tick))
    rounding = ROUND_FLOOR if side == 1 else ROUND_CEILING
    return float((Decimal(str(close)) / step).to_integral_value(rounding=rounding) * step)


def run(bars, costs, *, buffers=None, mask=None, maker_bps=2):
    """Optional LS10 taker mode uses signal-time stop buffers in price units."""
    _check(bars)
    passive = buffers is None
    maker = maker_bps
    taker, slip = costs['fee_bps'], costs['slip_bps']
    tick, funding = costs.get('tick', .1), costs['funding']
    if (not all(_number(x) and 0 <= x < 10000 for x in (maker, taker, slip))
            or not _number(tick) or tick <= 0):
        raise ValueError('invalid maker assumptions')
    if funding is not None and not isinstance(funding, dict):
        raise ValueError('expected funding schedule')
    allowed = permits(bars, dict(costs, tick=tick)) if mask is None else mask
    entry_fee, exit_fee, slip = maker/10000, taker/10000, slip/10000
    if not passive:
        entry_fee = exit_fee
    cash = peak = mark = day_start = week_start = 1000.
    drawdown = 0.
    pending = trade = None
    trades, rejected = [], Counter()
    attempts = fills = 0
    for i, (bar, signal) in enumerate(zip(bars, _signals(bars, 'LS02'))):
        t, opening = bar['time'], bar['open']
        if t % DAY == 0:
            day_start = mark
            if (t // DAY + 3) % 7 == 0:
                week_start = mark
        if trade and funding is not None and t % (32*BAR) == 0:
            rate = funding.get(t)
            if not _number(rate):
                raise ValueError('missing funding for held position')
            paid = side * size * opening * rate
            cash -= paid
            trade['funding'] += paid
        if pending:
            attempts += 1
            side, extreme, entry = pending
            pending = None
            extra = 0 if passive else buffers[t-BAR]
            if not _number(extra) or extra < 0:
                raise ValueError('invalid stop buffer')
            if not passive:
                entry = opening * (1+side*slip)
            stop = extreme - side * (tick+extra)
            distance = side * (entry-stop)
            target = entry + side * 2 * distance
            if (min(entry, stop, distance, target, cash) <= 0
                    or (not passive and (side*(opening-stop) <= 0 or entry+side*3*distance <= 0))):
                rejected['invalid_order'] += 1
            elif passive and side * (opening-entry) <= 0:
                rejected['post_only_cross'] += 1
            else:
                stop_fill = stop * (1-side*slip)
                loss = side*(entry-stop_fill) + entry*entry_fee + stop_fill*exit_fee
                budget = cash * .00499999999999
                size = min(budget/loss, cash/(entry*(1+entry_fee)))
                state = dict(equity=cash, day_start=day_start, week_start=week_start,
                             peak=peak, open_risk=0., group_risk={'BTC':0.},
                             stopped=costs.get('stopped',False))
                ok, reason = allow(state,dict(action='entry', group='BTC', risk=size*loss))
                through = bar['low'] < entry if side == 1 else bar['high'] > entry
                if not ok:
                    rejected[reason] += 1
                elif passive and (not through or bar['volume'] <= 0):
                    rejected['expired'] += 1
                else:
                    fills += 1
                    before = cash
                    regime = 'unknown'
                    if i >= 97:
                        change = bars[i-1]['close']/bars[i-97]['close']-1
                        regime = 'up' if change > .01 else 'down' if change < -.01 else 'flat'
                    trade = dict(regime=regime, entry_time=t, signal_time=t-BAR,
                                 side=side, entry=entry, stop=stop, fees=size*entry*entry_fee,
                                 funding=0., size=size)
                    cash -= trade['fees']
        if trade:
            worst, best = (bar['low'],bar['high']) if side == 1 else (bar['high'],bar['low'])
            stopped = side*(worst-stop) <= 0
            if stopped or ((not passive or t > trade['entry_time']) and side*(best-target) >= 0):
                price = side*min(side*stop,side*opening) if stopped else target
                fill = price*(1-side*slip)
                cash += size*(side*(fill-entry)-fill*exit_fee)
                trade['fees'] += size*fill*exit_fee
                trade.update(exit_time=t+BAR,net=cash-before,reason='stop' if stopped else 'target')
                trades.append(trade)
                trade = None
        elif signal:
            if allowed[t]:
                pending = (*signal, _limit(bar['close'],tick,signal[0]))
            else:
                rejected['veto'] += 1
        mark = cash
        if trade:
            fill = bar['close']*(1-side*slip)
            mark += size*(side*(fill-entry)-fill*exit_fee)
        peak = max(peak,mark)
        drawdown = max(drawdown,1-mark/peak)
    return dict(variant='LS09' if passive else 'LS10',status='ok' if bars else 'insufficient_data',
                trades=trades,equity=mark,open=int(bool(trade)),drawdown=drawdown,
                rejected=dict(rejected),spot_short_proxy=funding is None,
                attempts=attempts,fills=fills,missed=rejected['expired'],
                rejected_fills=attempts-fills-rejected['expired'],maker_fee_bps=maker if passive else None)

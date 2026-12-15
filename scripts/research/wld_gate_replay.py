"""Fixed-rules WLD-USDT-SWAP historical paper comparison; never places orders."""
from collections import deque
from math import isfinite
from statistics import median

from macd_cross_paper import _position, _valuation
from volume_replay import DAY_FEE, DAY_NOTIONAL, IMPACT

STEP = 30 * 60 * 1000
CHANNEL = 48
SLOPE = 8
WARMUP = CHANNEL + SLOPE
HOLD = CHANNEL * STEP
STOP, TARGET = .02, .06


class Book:
    def __init__(self, arm):
        self.arm = arm
        self.position = None
        self.ledger = []
        self.realized = 0.
        self.peak = 1000.
        self.drawdown = 0.

    def mark(self, price):
        unrealized = 0.
        if self.position:
            unrealized = _valuation(self.position, price)['netPnl'] - self.position['funding_paid']
        equity = 1000. + self.realized + unrealized
        self.peak = max(equity, self.peak)
        self.drawdown = max(self.drawdown, 100 * (1 - equity / self.peak))

    def enter(self, signal, price, ts):
        p = _position(signal['side'], price, ts)
        p.update(stop=p['entryFill'] * (1 - p['side'] * STOP),
                 target=p['entryFill'] * (1 + p['side'] * TARGET),
                 signal_ms=signal['signal_ms'], funding_paid=0., gate=signal['approved'])
        self.position = p
        signal[self.arm] = 'entered'
        self.mark(price)

    def close(self, price, ts, reason):
        p = self.position
        v = _valuation(p, price)
        net = v['netPnl'] - p['funding_paid']
        self.ledger.append(dict(signal_ms=p['signal_ms'], gate=p['gate'], side=p['side'],
                                entry_ms=p['entryAt'], exit_bar_ms=ts,
                                entry_fill=p['entryFill'], exit_fill=v['exitFill'],
                                gross=v['grossPnl'], slippage=-v['impactPnl'], fees=v['fees'],
                                funding_paid=p['funding_paid'], net=net, reason=reason))
        self.realized += net
        self.position = None
        self.mark(price)

    def process(self, ts, opening, high, low, close, signal, settlement):
        p = self.position
        same_side = bool(p and signal and p['side'] == signal['side'])
        if p:
            side = p['side']
            if settlement is not None:
                rate, mark_price = settlement
                p['funding_paid'] += side * p['quantity'] * rate * mark_price
            # Resting stops and targets precede newly scheduled open orders on gaps.
            if side * (opening - p['stop']) <= 0:
                self.close(opening, ts, 'gap_stop')
            elif side * (opening - p['target']) >= 0:
                self.close(p['target'], ts, 'target')
            else:
                self.mark(opening)
                if signal and not same_side:
                    self.close(opening, ts, 'opposing_breakout')
                elif ts - p['entryAt'] >= HOLD:
                    self.close(opening, ts, 'time')
        if signal:
            if same_side:
                signal[self.arm] = 'already_held'
            elif self.arm == 'filtered' and not signal['approved']:
                signal[self.arm] = 'rejected'
            else:
                self.enter(signal, opening, ts)

        p = self.position
        if p:
            adverse, favorable = (low, high) if p['side'] == 1 else (high, low)
            if p['side'] * (adverse - p['stop']) <= 0:
                self.close(p['stop'], ts, 'stop')
            elif p['side'] * (favorable - p['target']) >= 0:
                self.close(p['target'], ts, 'target')
        self.mark(close)

    def report(self):
        ledger = self.ledger
        winners = sorted((t['net'] for t in ledger if t['net'] > 0), reverse=True)
        return dict(trades=len(ledger), wins=len(winners), net=self.realized,
                    drawdown_pct=self.drawdown, fees=sum(t['fees'] for t in ledger),
                    slippage=sum(t['slippage'] for t in ledger),
                    funding_paid=sum(t['funding_paid'] for t in ledger),
                    net_ex_top3=self.realized-sum(winners[:3]), winners_removed=len(winners[:3]),
                    long_trades=sum(t['side'] == 1 for t in ledger),
                    short_trades=sum(t['side'] == -1 for t in ledger), ledger=ledger)


def replay(bars, funding, start_ms, end_ms):
    """Feed all closed bars from at least 56 slots before start, with verified funding.

    The runner checks missing settlements against venue history. This engine requires
    actual boundary funding marks. The final close precedes end-exclusive settlement.
    """
    if start_ms % STEP or end_ms % STEP or end_ms <= start_ms:
        raise ValueError('Expected positive aligned half-open UTC window')
    first = start_ms - WARMUP * STEP
    expected = first
    settlements = {}
    for when, (rate, price) in funding.items():
        when = int(when)
        if not start_ms <= when < end_ms:
            continue
        rate, price = float(rate), float(price)
        if (when % STEP or when in settlements or not isfinite(rate) or abs(rate) >= 1
                or not isfinite(price) or price <= 0):
            raise ValueError('Invalid funding boundary or mark')
        settlements[when] = (rate, price)

    previous = deque(maxlen=CHANNEL)
    emas = deque(maxlen=SLOPE+1)
    events = []
    books = [Book('baseline'), Book('filtered')]
    pending = None
    for row in bars:
        ts = int(row[0])
        if ts < first or ts >= end_ms:
            continue
        if ts != expected:
            raise ValueError(f'Missing or out-of-order candle: expected {expected}, got {ts}')
        expected += STEP
        opening, high, low, close, volume = map(float, row[1:6])
        if (not all(isfinite(x) for x in (opening, high, low, close, volume)) or volume < 0
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError('Invalid OHLC or base volume')
        if emas:
            emas.append(emas[-1] + (close - emas[-1]) * 2 / (CHANNEL+1))
        elif len(previous) == CHANNEL-1:
            emas.append((sum(b[2] for b in previous) + close) / CHANNEL)
        if ts >= start_ms:
            for book in books:
                book.process(ts, opening, high, low, close, pending, settlements.get(ts))
            if ts + STEP == end_ms:
                for book in books:
                    if book.position:
                        book.close(close, ts, 'window_end')
            upper = max(b[0] for b in previous)
            lower = min(b[1] for b in previous)
            side = int(close > upper) - int(close < lower)
            pending = None
            if side:
                threshold = median(b[3] for b in previous)
                trend = side * (close - emas[-1]) > 0 and side * (emas[-1] - emas[0]) > 0
                active = volume > threshold
                status = 'end_of_window' if ts + STEP == end_ms else 'pending'
                pending = dict(signal_ms=ts+STEP, side=side, level=upper if side == 1 else lower,
                               close=close, ema=emas[-1], ema_8_bars_ago=emas[0],
                               volume=volume, prior_volume_median=threshold,
                               trend=trend, activity=active, approved=trend and active,
                               baseline=status, filtered=status)
                events.append(pending)
        previous.append((high, low, close, volume))
    if expected != end_ms:
        raise ValueError(f'Missing candles through {end_ms}: first missing {expected}')
    reports = {book.arm: book.report() for book in books}
    rejected_base = [t for t in reports['baseline']['ledger'] if not t['gate']]
    return dict(start_ms=start_ms, end_ms=end_ms, rules=dict(channel_bars=CHANNEL,
                ema_period=CHANNEL, slope_bars=SLOPE, stop_pct=STOP*100, target_pct=TARGET*100,
                max_hold_hours=24, stake_usdt=DAY_NOTIONAL, initial_usdt=1000,
                fee_per_side=DAY_FEE, impact_per_side=IMPACT,
                drawdown_basis='bar opens, closes and realized fills, net of estimated exit costs',
                terminal_exit='liquidate at final included bar close before end settlement',
                ambiguous_bar='stop first', entry='next bar open',
                volume_gate='strictly above prior 48-bar median base volume',
                trend_gate='close and EMA48 eight-bar slope agree with breakout direction'),
                accounts=reports, signals=events,
                rejected_count=sum(e['filtered'] == 'rejected' for e in events),
                rejected_baseline_trades=len(rejected_base),
                rejected_baseline_net=sum(t['net'] for t in rejected_base))

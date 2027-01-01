"""Offline rules, UTC bar starts in seconds. Rates are fractions, ATR is SMA."""
from dataclasses import dataclass, replace
from math import isfinite
from statistics import median


def number(x):
    return type(x) in (float, int) and isfinite(x)


@dataclass(frozen=True)
class Bar:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    oi: float | None = None

    def valid(self):
        return (type(self.ts) is int and self.ts >= 0
                and all(number(x) and x > 0 for x in
                        (self.open, self.high, self.low, self.close, self.volume))
                and self.low <= min(self.open, self.close)
                and max(self.open, self.close) <= self.high)


def atr(b):
    return sum(max(y.high, x.close) - min(y.low, x.close)
               for x, y in zip(b[-21:-1], b[-20:])) / 20


def healthy(b, step, now, reference, clock_error):
    """Reference is independent same-close evidence, mandatory even for spikes."""
    return (len(b) >= 22 and all(x.valid() and x.ts % step == 0 for x in b)
            and all(y.ts - x.ts == step for x, y in zip(b, b[1:]))
            and number(now) and 0 <= now - b[-1].ts - step <= 90
            and number(clock_error) and abs(clock_error) < 1
            and number(reference) and reference > 0
            and abs(b[-1].close - reference) <= .005 * reference
            and atr(b[:-1]) > 0)


@dataclass(frozen=True)
class Signal:
    ts: int
    side: int
    distance: float
    history: tuple
    size_factor: float = 1.
    target: float | None = None
    fixed_stop: float | None = None

    def fill(self, ts, price):
        """Exact next open simulation. Portfolio gates and costs remain external."""
        if ts != self.ts or not number(price) or price <= 0:
            return None
        stop = self.fixed_stop if self.target is not None else price - self.side * self.distance
        if not number(stop) or stop <= 0 or self.side * (price - stop) <= 0:
            return None
        if self.target is not None and self.side * (self.target - price) <= 0:
            return None
        return Position(self, stop, ts, self.history)


@dataclass(frozen=True)
class Position:
    signal: Signal
    stop: float
    ts: int
    history: tuple
    held: int = 0
    closed: bool = False

    def advance(self, bar):
        """Process completed bar. Stop wins ambiguity. New trail applies next bar."""
        if self.closed or not bar.valid() or bar.ts != self.ts:
            raise ValueError("closed or invalid exit history")
        side, target = self.signal.side, self.signal.target
        low, high = (bar.low, bar.high) if side == 1 else (bar.high, bar.low)
        if side * (low - self.stop) <= 0:
            return replace(self, closed=True), side * min(side * bar.open, side * self.stop)
        if target is not None:
            if side * (high - target) >= 0 or self.held + 1 >= 12:
                return replace(self, closed=True), target if side * (high - target) >= 0 else bar.close
            return replace(self, ts=self.ts + 3600, held=self.held + 1), None
        window = (*self.history, bar)[-20:]
        stop = (max(self.stop, min(x.low for x in window)) if side == 1
                else min(self.stop, max(x.high for x in window)))
        return replace(self, stop=stop, ts=self.ts + 14400, history=window,
                       held=self.held + 1), None


def trend(bars, *, now, reference, clock_error, rank, funding8h, spread,
          clear, small_cap, volume_usd):
    """Rank by prior 30-day volume, volume_usd is prior day's turnover."""
    if (len(bars) < 56 or not healthy(bars, 14400, now, reference, clock_error)
            or type(rank) is not int or not 1 <= rank <= 20 or clear is not True
            or not number(spread) or not 0 <= spread < .0005
            or not number(funding8h) or not number(volume_usd) or volume_usd <= 0):
        return None
    price, prior = bars[-1].close, bars[-56:-1]
    if price > max(x.high for x in prior):
        side = 1
    elif price < min(x.low for x in prior) and small_cap is False:
        side = -1
    else:
        return None
    if side * funding8h > .0005:
        return None
    factor = .5 if side == -1 and volume_usd < 50_000_000 else 1.
    return Signal(bars[-1].ts + 14400, side, 2 * atr(bars), tuple(bars[-20:]), factor)


def flush(bars, *, now, reference, clock_error, news, news_ts, funding_before=None):
    """news_ts is CLEAN verdict time for this event. funding_before precedes spike."""
    if (not healthy(bars, 3600, now, reference, clock_error)
            or news != "CLEAN" or not number(news_ts)):
        return None
    for i in range(len(bars) - 2, max(20, len(bars) - 8), -1):
        event = bars[i]
        if not event.ts + 3600 <= news_ts <= event.ts + 4200:
            continue
        a = atr(bars[i-21:i])
        if (a <= 0 or abs(event.close - event.open) <= 3 * a
                or event.volume <= 3 * median(x.volume for x in bars[i-20:i])
                or not all(number(x.oi) and x.oi > 0 for x in bars[i-4:i+1])
                or event.oi > .95 * bars[i-4].oi):
            continue
        side = 1 if event.close < event.open else -1
        if side == -1 and not (number(funding_before) and funding_before < 0):
            continue
        for j in range(i + 1, len(bars)):
            prev = bars[j-1]
            boundary = prev.high if side == 1 else prev.low
            if side * (bars[j].close - boundary) > 0:
                if j == len(bars) - 1:
                    extreme = event.low if side == 1 else event.high
                    return Signal(bars[j].ts + 3600, side, 0, (), target=event.open,
                                  fixed_stop=extreme - side * .25 * a)
                break
    return None

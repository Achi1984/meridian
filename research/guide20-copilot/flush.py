"""Offline Flush signal reference; no execution, news filter or market data access.

Bars are consecutive completed one-hour bars, timestamped by their UTC start
in seconds. OI is the observation at each bar's close. Funding observations
are timestamped when known; only the last one before the event bar starts is
used. Each event yields at most its first confirmation, independently of other
events. Inputs must already be aligned and available at their stated times.
"""

from dataclasses import dataclass
from math import isfinite
from statistics import median

HOUR = 3600


@dataclass(frozen=True)
class Bar:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    oi: float | None = None


@dataclass(frozen=True)
class Funding:
    ts: int
    rate: float


@dataclass(frozen=True)
class Signal:
    event_index: int
    confirmation_index: int
    side: int  # 1 = long, -1 = short
    atr: float


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def _validate(bars, funding):
    for bar in bars:
        if (type(bar.ts) is not int or bar.ts < 0
                or not all(_number(x) and x > 0
                           for x in (bar.open, bar.high, bar.low, bar.close))
                or not _number(bar.volume) or bar.volume < 0
                or bar.low > min(bar.open, bar.close)
                or bar.high < max(bar.open, bar.close)
                or (bar.oi is not None and
                    (not _number(bar.oi) or bar.oi <= 0))):
            raise ValueError("invalid bar")
    if any(b.ts - a.ts != HOUR for a, b in zip(bars, bars[1:])):
        raise ValueError("bars must be consecutive hours")
    for observation in funding:
        if (type(observation.ts) is not int or observation.ts < 0
                or not _number(observation.rate)):
            raise ValueError("invalid funding observation")
    if any(b.ts <= a.ts for a, b in zip(funding, funding[1:])):
        raise ValueError("funding observations must be strictly ordered")


def flush_signals(bars, funding=()):
    """Return confirmed signals using only preceding ATR, volume, OI and funding.

    The 20 true ranges before an event require 21 preceding bars. Confirmation
    is the first of the next six closes strictly beyond the preceding bar's
    high (long) or low (short); incomplete windows do not imply a signal.
    """
    bars, funding = tuple(bars), tuple(funding)
    _validate(bars, funding)
    signals = []
    funding_index = 0
    last_rate = None
    for i in range(21, len(bars)):
        event = bars[i]
        while funding_index < len(funding) and funding[funding_index].ts < event.ts:
            last_rate = funding[funding_index].rate
            funding_index += 1
        prior = bars[i - 20:i]
        atr = sum(max(bar.high - bar.low, abs(bar.high - bars[k - 1].close),
                      abs(bar.low - bars[k - 1].close))
                  for k, bar in enumerate(prior, i - 20)) / 20
        if (abs(event.close - event.open) <= 3 * atr
                or event.volume <= 3 * median(bar.volume for bar in prior)
                or event.oi is None or bars[i - 4].oi is None
                or event.oi > .95 * bars[i - 4].oi):
            continue
        side = 1 if event.close < event.open else -1
        if side == -1 and (last_rate is None or last_rate >= 0):
            continue
        for j in range(i + 1, min(i + 7, len(bars))):
            boundary = bars[j - 1].high if side == 1 else bars[j - 1].low
            if side * (bars[j].close - boundary) > 0:
                signals.append(Signal(i, j, side, atr))
                break
    return signals

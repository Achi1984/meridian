"""Synthetic/offline RE59 eligibility for five-minute, start-stamped bars.

This is not a market calendar, data-source adapter, backtest, or fill evidence.
Inputs are limited to the research window from 2013 through 30 November 2026.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import math
from zoneinfo import ZoneInfo


NEW_YORK = ZoneInfo("America/New_York")
FIRST_DATE = date(2013, 1, 1)
LAST_DATE = date(2026, 11, 30)
OPEN = time(9, 30)
REGULAR_CLOSE = time(16, 0)
STEP = timedelta(minutes=5)


@dataclass(frozen=True)
class Session:
    day: date
    close: time


@dataclass(frozen=True)
class Bar:
    timestamp: datetime
    open: float
    close: float


@dataclass(frozen=True)
class Decision:
    day: date
    reasons: tuple[str, ...]
    previous_close: float | None = None
    positive_gap: bool | None = None
    positive_first_block: bool | None = None


def _price(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def _valid_bar(bar):
    return _price(bar.open) and _price(bar.close)


def _times(session):
    start = datetime.combine(session.day, OPEN)
    end = datetime.combine(session.day, session.close)
    result = []
    while start < end:
        result.append(start.time())
        start += STEP
    return result


def check_sessions(calendar, bars):
    """Return one decision per scheduled session; calendar completeness is external.

    The caller must supply the complete, independently verified exchange calendar,
    including shortened sessions and the session immediately before the first
    candidate. An omitted calendar session cannot be detected here. Bars must
    belong to one instrument and contain regular hours only. Only positive,
    finite integer/float open and close prices are checked, not high, low or
    volume. A unique closing bar supplies the previous close even if earlier
    bars that day are missing; all bars of a candidate session must be present.
    The first block runs from 09:30 through 10:00. Signals are strict comparisons
    and are reported only after the whole day has been checked.
    """
    calendar = list(calendar)
    if any(not isinstance(s.day, date) or isinstance(s.day, datetime)
           or not isinstance(s.close, time) or s.close.tzinfo is not None
           or s.day < FIRST_DATE or s.day > LAST_DATE
           or s.day.weekday() >= 5 or s.close <= OPEN
           or s.close > REGULAR_CLOSE or s.close.second or s.close.microsecond
           or (s.close.hour * 60 + s.close.minute - 570) % 5
           for s in calendar):
        raise ValueError("invalid session calendar")
    if any(a.day >= b.day for a, b in zip(calendar, calendar[1:])):
        raise ValueError("session calendar must be strictly increasing")

    by_day = defaultdict(list)
    known_days = {s.day for s in calendar}
    for bar in bars:
        if bar.timestamp.tzinfo is None or bar.timestamp.utcoffset() is None:
            raise ValueError("bar timestamps must be timezone-aware")
        local = bar.timestamp.astimezone(NEW_YORK)
        if local.date() not in known_days:
            raise ValueError("bar outside session calendar")
        by_day[local.date()].append((local.time().replace(tzinfo=None), bar))

    decisions = []
    for index, session in enumerate(calendar):
        expected = set(_times(session))
        observed = by_day[session.day]
        counts = Counter(t for t, _ in observed)
        reasons = []
        if session.close != REGULAR_CLOSE:
            reasons.append("short_session")
        if set(counts) != expected or any(n != 1 for n in counts.values()):
            reasons.append("incomplete_or_duplicate_bars")
        if any(not _valid_bar(bar) for _, bar in observed):
            reasons.append("invalid_price")

        previous_close = None
        if index:
            previous = calendar[index - 1]
            close_time = _times(previous)[-1]
            closing_bars = [bar for t, bar in by_day[previous.day] if t == close_time]
            if len(closing_bars) == 1 and _valid_bar(closing_bars[0]):
                previous_close = closing_bars[0].close
        if previous_close is None:
            reasons.append("previous_close_unproven")

        if reasons:
            decisions.append(Decision(session.day, tuple(reasons)))
            continue
        bar_at = dict(observed)
        opening = bar_at[OPEN].open
        first_block_close = bar_at[time(9, 55)].close
        decisions.append(Decision(session.day, (), previous_close,
                                  opening > previous_close,
                                  first_block_close > opening))
    return decisions

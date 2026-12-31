"""Synthetic, offline reference for UTC weekly coverage and strict pairs."""
from datetime import datetime, timedelta, timezone

ARMS = ('ALGO-120', 'ALGO-240', 'WLD')
MINUTE = timedelta(minutes=1)
WEEK = timedelta(days=7)
FORWARD = datetime(2027, 1, 1, tzinfo=timezone.utc)


def utc_minute(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError('expected aware datetime')
    value = value.astimezone(timezone.utc)
    if value.second or value.microsecond:
        raise ValueError('expected minute boundary')
    return value


def monday(value):
    day = value.replace(hour=0, minute=0, second=0, microsecond=0)
    return day - timedelta(days=day.weekday())


def weeks(begin, end, observed, strict_outcomes):
    """Partition [begin,end) by UTC week and phase; never fill missing evidence.

    observed maps each arm to its observed minute timestamps. strict_outcomes
    contains (warning minute, status) for already selected first warnings;
    only status 'paired' is a strict journal pair.
    """
    begin, end = utc_minute(begin), utc_minute(end)
    if begin >= end or set(observed) != set(ARMS):
        raise ValueError('window or arms')
    slots = {}
    for arm in ARMS:
        slots[arm] = {utc_minute(t) for t in observed[arm]}
        if any(not begin <= t < end for t in slots[arm]):
            raise ValueError('observation outside window')
    outcomes = []
    for timestamp, status in strict_outcomes:
        timestamp = utc_minute(timestamp)
        if not begin <= timestamp < end or not isinstance(status, str) or not status:
            raise ValueError('invalid strict outcome')
        outcomes.append((timestamp, status))

    result = []
    start = begin
    while start < end:
        week_start = monday(start)
        stop = min(end, week_start + WEEK)
        if start < FORWARD < stop:
            stop = FORWARD
        expected = int((stop - start) // MINUTE)
        missing = {arm: expected - sum(start <= t < stop for t in slots[arm])
                   for arm in ARMS}
        statuses = [status for t, status in outcomes if start <= t < stop]
        pairs = statuses.count('paired')
        failures = len(statuses) - pairs
        full = start == week_start and stop == week_start + WEEK
        reasons = []
        if not full:
            reasons.append('partial_week')
        if any(missing.values()):
            reasons.append('missing_minutes')
        if failures:
            reasons.append('strict_pair_failure')
        if not pairs:
            reasons.append('no_strict_pairs')
        result.append(dict(week_start=week_start, begin=start, end=stop,
                           phase='technical' if start < FORWARD else 'forward',
                           full=full, expected=expected, missing=missing,
                           pairs=pairs, failures=failures, blocked=reasons))
        start = stop
    return result

"""Synthetic, offline first-warning reference; not a trading or execution model.

Inputs already identify a position by (arm, start). Times are UTC milliseconds.
The caller supplies coverage separately for each phase; this reference does not
infer coverage, prices, costs, fills, or position identity from market data.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from math import fsum, isfinite


FORWARD = 1798761600000  # 2027-01-01 00:00 UTC, by warning candle
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def week_start(ms):
    """Return the UTC Monday date containing the warning candle."""
    if type(ms) is not int or ms < 0:
        raise ValueError('invalid timestamp')
    day = (EPOCH + timedelta(milliseconds=ms)).date()
    return (day - timedelta(days=day.weekday())).isoformat()


def reference(warnings, coverage):
    """Lock the earliest provisional warning before inspecting its pair.

    The strict journal pair is represented only by its status and synthetic
    early-minus-late value. Phase and week use the candle, selection uses
    receipt time, and the same position stays locked across the phase boundary.
    Any supplied non-paired status blocks the phase, including no_budget;
    unlike QF131's portfolio scope, this reference does not exclude it.
    """
    if set(coverage) != {'technical', 'forward'} or any(
            type(value) is not bool for value in coverage.values()):
        raise ValueError('coverage must specify both phases')
    candidates = []
    seen = set()
    for warning in warnings:
        arm, start, bar, received = (warning[k] for k in ('arm', 'start', 'bar', 'received'))
        if (not isinstance(arm, str) or not arm
                or any(type(t) is not int or t < 0 for t in (start, bar, received))
                or not start <= bar <= received or type(warning['provisional']) is not bool):
            raise ValueError('invalid warning identity or timestamp')
        status, delta = warning['pair_status'], warning['delta']
        if not isinstance(status, str) or not status:
            raise ValueError('invalid pair status')
        if status == 'paired':
            if type(delta) not in (int, float) or not isfinite(delta):
                raise ValueError('invalid paired delta')
        elif delta is not None:
            raise ValueError('unpaired delta')
        if not warning['provisional']:
            continue
        order = (arm, start, received)
        if order in seen:
            raise ValueError('ambiguous first warning')
        seen.add(order)
        candidates.append(warning)

    selected = []
    locked = set()
    for warning in sorted(candidates, key=lambda w: w['received']):
        key = warning['arm'], warning['start']
        if key in locked:
            continue
        locked.add(key)
        selected.append(dict(warning, phase='forward' if warning['bar'] >= FORWARD else 'technical',
                             week=week_start(warning['bar'])))

    phases = {}
    for phase in ('technical', 'forward'):
        rows = [w for w in selected if w['phase'] == phase]
        failures = Counter(w['pair_status'] for w in rows if w['pair_status'] != 'paired')
        pairs = [w['delta'] for w in rows if w['pair_status'] == 'paired']
        subtotal = fsum(pairs) if pairs else None
        phases[phase] = dict(selected=len(rows), paired=len(pairs), failures=dict(failures),
                             paired_delta=subtotal,
                             complete_delta=subtotal if coverage[phase] and not failures else None)
    return dict(selected=selected, phases=phases)

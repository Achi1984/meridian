"""BTCUSDT spot, last two completed UTC daily closes before the signal."""
from datetime import datetime, timedelta, timezone

import prices  # m20next, checks the local archives through November 2026


def phases(root, events):
    entries = {int(t) for t in events.entry}
    if any(t % 86400000 != 900000 or not 1643414400000 <= t < 1796083200000
           for t in entries):
        raise ValueError('expected historical rotation signals at 00:15 UTC')
    closes = dict(prices.build(root))
    result = {}
    for t in sorted(entries):
        day = datetime.fromtimestamp(t / 1000, timezone.utc).date()
        latest = closes.get(day - timedelta(days=1))
        previous = closes.get(day - timedelta(days=2))
        if latest is None or previous is None:
            result[t] = 'unknown'
        else:
            result[t] = 'up' if latest > previous else 'flat_down'
    return result

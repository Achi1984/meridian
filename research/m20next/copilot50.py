"""Isolated weekly net PnL concentration calculation."""

import math
from datetime import date


def without5(rows):
    """Sum weekly net PnL after excluding up to five positive weeks."""
    weekly = {}
    for day, pnl in rows:
        parsed = date.fromisoformat(day)
        if parsed.isoformat() != day:
            raise ValueError("date must be in YYYY-MM-DD format")
        if parsed > date(2026, 11, 30):
            raise ValueError("date exceeds the 2026-11-30 cutoff")
        if not math.isfinite(pnl):
            raise ValueError("net PnL must be finite")
        iso = parsed.isocalendar()
        weekly.setdefault((iso.year, iso.week), []).append(pnl)

    totals = sorted((math.fsum(values) for values in weekly.values()), reverse=True)
    excluded = min(5, sum(total > 0 for total in totals))
    return math.fsum(totals[excluded:])


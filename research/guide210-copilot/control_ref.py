"""Analytical reference for the week-and-side matched random control."""

from datetime import datetime, timezone
from math import fsum


def expected(rows):
    """Return expected total net R for uniformly sampled, count-matched rows."""
    groups = {}
    for start, side, net_r, keep in rows:
        iso = datetime.fromtimestamp(start, timezone.utc).isocalendar()
        values, kept = groups.setdefault((iso.year, iso.week, side), ([], 0))
        values.append(net_r)
        groups[(iso.year, iso.week, side)] = (values, kept + bool(keep))

    return fsum(fsum(values) * (kept / len(values))
                for values, kept in groups.values() if kept)

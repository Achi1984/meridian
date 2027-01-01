"""Isolated reference for the BTCUSDT open-interest comparison."""

from datetime import date
from decimal import Decimal, InvalidOperation


def rising(rows, day):
    try:
        if date.fromisoformat(day).isoformat() != day:
            return None
    except (TypeError, ValueError):
        return None

    times = (f"{day} 00:05:00", f"{day} 00:15:00")
    values = {}
    for row in rows:
        timestamp = row.get("create_time")
        if row.get("symbol") != "BTCUSDT" or timestamp not in times:
            continue
        if timestamp in values:
            return None
        raw = row.get("sum_open_interest")
        if isinstance(raw, bool):
            return None
        try:
            value = Decimal(str(raw))
        except (InvalidOperation, ValueError):
            return None
        if not value.is_finite() or value <= 0:
            return None
        values[timestamp] = value

    if len(values) != 2:
        return None
    return values[times[1]] > values[times[0]]

"""Unabhängige Referenz: keine zwei gleichzeitig offenen Positionen pro Symbol."""
import math
from datetime import datetime, timezone

_VENUE_RANK = {"binance": 0, "okx": 1}


def _minute(value, name):
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(None):
            raise ValueError(f"{name}: nur UTC-Zeit erlaubt")
        if value.second or value.microsecond:
            raise ValueError(f"{name}: keine ganze Minute")
        return int(value.timestamp()) // 60
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name}: ganze Minute erwartet")
    return value


def _check(row):
    if len(row) != 6:
        raise ValueError("Zeile braucht (id, symbol, venue, start, end, volume)")
    pid, symbol, venue, start, end, volume = row
    if not isinstance(venue, str) or venue.casefold() not in _VENUE_RANK:
        raise ValueError(f"unbekannte Börse: {venue!r}")
    start, end = _minute(start, "start"), _minute(end, "end")
    if end <= start:
        raise ValueError("end muss nach start liegen")
    if isinstance(volume, bool) or not isinstance(volume, (int, float)):
        raise ValueError("volume muss eine Zahl sein")
    if not math.isfinite(volume) or volume < 0:
        raise ValueError("volume muss endlich und >= 0 sein")
    return pid, symbol, _VENUE_RANK[venue.casefold()], start, end, volume


def choose(rows):
    """Gibt die Menge der akzeptierten ids zurück.

    Je Symbol frühester Start zuerst; bei Gleichstand höhere volume, dann
    Binance vor OKX, dann id. Intervalle sind [start, end).
    """
    checked = [_check(r) for r in rows]
    ids = [c[0] for c in checked]
    if len(set(ids)) != len(ids):
        raise ValueError("ids müssen eindeutig sein")
    checked.sort(key=lambda c: (c[3], -c[5], c[2], c[0]))
    free_from = {}
    accepted = set()
    for pid, symbol, _rank, start, end, _vol in checked:
        if start >= free_from.get(symbol, start):
            accepted.add(pid)
            free_from[symbol] = end
    return accepted

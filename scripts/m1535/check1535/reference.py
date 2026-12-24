"""Listing-Reihenfolge Binance gegen OKX anhand der Starttage (UTC-Datum)."""
from datetime import date


def _parse(value, name):
    if not isinstance(value, str):
        raise ValueError(f"{name}: ISO-Datumsstring erwartet")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{name}: ungültiges Datum {value!r}") from exc


def cohort(binance, okx):
    """Gibt 'okx_first', 'same' oder 'binance_first' zurück; ValueError bei ungültigem Datum."""
    b = _parse(binance, "binance")
    o = _parse(okx, "okx")
    if o < b:
        return "okx_first"
    if o > b:
        return "binance_first"
    return "same"

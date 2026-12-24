"""Unabhängige Referenz für die Regimeprüfung (M14.37)."""
import math


def _preis(wert, name):
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise ValueError(f"{name}: Preis muss eine Zahl sein")
    if not math.isfinite(wert) or wert <= 0:
        raise ValueError(f"{name}: Preis muss endlich und positiv sein")
    return wert


def block(conflict, last_close, previous_close):
    """True genau dann, wenn conflict und last_close < previous_close."""
    if not isinstance(conflict, bool):
        raise ValueError("conflict muss bool sein")
    last = _preis(last_close, "last_close")
    prev = _preis(previous_close, "previous_close")
    return conflict and last < prev

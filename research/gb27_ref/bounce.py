"""Unabhängige Rücklaufkontrolle (GB27), nur synthetische Eingaben."""
import math


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} muss eine Zahl sein")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} muss positiv und endlich sein")


def bounce(low15, close, after5):
    """True genau wenn close < after5 < low15, sonst False."""
    _check("low15", low15)
    _check("close", close)
    _check("after5", after5)
    return close < after5 < low15

"""QT539 unabhängige Ausführungsreferenz (isolierte Forschung, nur Standardbibliothek)."""
import math


def _check(name, value, nonneg=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} muss eine Zahl sein")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} muss endlich sein")
    if nonneg and value < 0:
        raise ValueError(f"{name} darf nicht negativ sein")
    return value


def route(vol, sales, maker, taker):
    """Bei vol >= 5 taker, sonst maker * min(1, sales/1000)."""
    vol = _check("vol", vol, True)
    sales = _check("sales", sales, True)
    maker = _check("maker", maker)
    taker = _check("taker", taker)
    if vol >= 5:
        return taker
    return maker * min(1.0, sales / 1000.0)

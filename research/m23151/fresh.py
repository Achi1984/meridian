"""M23.151: Netto-PnL einer frischen Long-Zusatzposition (synthetisch, stdlib)."""
import math


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name}: endliche Zahl erwartet")
    return x


def _idx(x, name):
    if isinstance(x, bool) or not isinstance(x, int):
        raise ValueError(f"{name}: ganze Zahl erwartet")
    return x


def fresh(net, prices, start, end, size, bp):
    """Netto-PnL eines frischen Long-Einsatzes von start bis end.

    (net[end]-net[start]) * prices[0]/prices[start] * size/100
    minus zwei Gebühren (je bp Basispunkte) auf size.
    """
    if not isinstance(net, (list, tuple)) or not isinstance(prices, (list, tuple)):
        raise ValueError("net und prices müssen Listen sein")
    if len(net) != len(prices) or not net:
        raise ValueError("Listen müssen gleich lang und nicht leer sein")
    for v in net:
        _num(v, "net")
    for p in prices:
        if _num(p, "prices") <= 0:
            raise ValueError("prices müssen positiv sein")
    _idx(start, "start")
    _idx(end, "end")
    if not 0 <= start < end < len(net):
        raise ValueError("0 <= start < end < len(net) verletzt")
    _num(size, "size")
    if not 0 < size <= 50:
        raise ValueError("0 < size <= 50 verletzt")
    _num(bp, "bp")
    if bp not in (7, 14):
        raise ValueError("bp muss 7 oder 14 sein")
    gross = (net[end] - net[start]) * prices[0] / prices[start] * size / 100
    result = gross - 2 * size * bp / 10000
    if not math.isfinite(result):
        raise ValueError("Ergebnis nicht endlich")
    return result

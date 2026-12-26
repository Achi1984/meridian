"""Unabhängige Marktphasenreferenz (M19.127). Nur synthetisch nutzbar, keine Daten."""
import math

N = 28


def _check(name, values):
    if isinstance(values, (str, bytes)) or not hasattr(values, "__len__"):
        raise ValueError(f"{name}: Liste erwartet")
    if len(values) != N:
        raise ValueError(f"{name}: genau {N} Werte erforderlich")
    out = []
    for v in values:
        if v is None or isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{name}: ungültiger Wert {v!r}")
        f = float(v)
        if not math.isfinite(f):
            raise ValueError(f"{name}: nichtfiniter Wert")
        out.append(f)
    return out


def phase(btc, eth):
    """Gibt (label, z) zurück. Älteste Werte zuerst."""
    b = _check("btc", btc)
    e = _check("eth", eth)
    r = [(x + y) / 2.0 for x, y in zip(b, e)]
    den = math.sqrt(sum(x * x for x in r))
    z = sum(r) / den if den > 0 else 0.0
    if z <= -1:
        label = "bear"
    elif z >= 1:
        label = "bull"
    else:
        label = "sideways"
    return label, z

"""Unabhängige Ausstiegskontrolle M20.114 (nur stdlib, rein synthetisch)."""
import math

ACTIVATE = 0.01
EXIT = 0.005


def exit_index(returns):
    """Nullbasierter Ausstiegsindex für Netto-Dezimalrenditen auf 15m-Marken.

    Die letzte Marke ist der reguläre Exit. Nach dem ersten Wert >= 0,01
    ist aktiviert. Der erste spätere Wert <= 0,005 bei Index j löst den
    Ausstieg bei min(j + 1, letzter Index) aus. Sonst gilt der letzte Index.
    """
    values = list(returns)
    if not values:
        raise ValueError("returns darf nicht leer sein")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("returns muss endliche Zahlen enthalten")
    last = len(values) - 1
    active = None
    for i, v in enumerate(values):
        if active is None:
            if v >= ACTIVATE:
                active = i
        elif v <= EXIT:
            return min(i + 1, last)
    return last

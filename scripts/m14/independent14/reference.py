"""Unabhängige Referenz für Signalzeiten (M14.03–04). Nur Standardbibliothek."""
from decimal import Decimal

N_PRICES = 7201
LAST = 1440
FACTOR = Decimal("1.05")


def entry(prices, stop, side):
    """Gibt den Einstiegsindex (+1) oder None zurück.

    short: nur bei Stopp (int 1..7200), erster Index ab Stopp bis inkl. 1440
    mit Preis <= 1.05*prices[0]. long: erster Index 1..1440 mit
    Preis >= 1.05*prices[0].
    """
    if side not in ("short", "long"):
        raise ValueError("side muss 'short' oder 'long' sein")
    if len(prices) != N_PRICES:
        raise ValueError("prices braucht 7201 Werte")
    p = [Decimal(str(x)) for x in prices]
    if any(x <= 0 for x in p):
        raise ValueError("Preise müssen positiv sein")
    limit = p[0] * FACTOR
    if side == "short":
        if stop is None:
            return None
        if isinstance(stop, bool) or not isinstance(stop, int) or not 1 <= stop <= 7200:
            raise ValueError("stop muss int 1..7200 oder None sein")
        for i in range(stop, LAST + 1):
            if p[i] <= limit:
                return i + 1
        return None
    for i in range(1, LAST + 1):
        if p[i] >= limit:
            return i + 1
    return None

"""Unabhängige Referenz: Ausstiegskontakt (Stop 1,5 % / Ziel 2,5 %) und Folgetransaktion."""
from decimal import Decimal

SL = Decimal("0.015")
TP = Decimal("0.025")
DELAY_MS = 1000


def contact(p, d, prints):
    """Gibt (index, "sl"|"tp", folgeindex|None) zurück, nullbasiert, oder None.

    d=1 Long, d=-1 Short. Erster Kontakt inklusive Gleichheit. Folgetransaktion:
    erste Transaktion nach dem Kontakt mit ms >= Kontakt-ms + 1000.
    Dezimalrechnung, damit Gleichheit an den Schwellen exakt gilt.
    """
    if d not in (1, -1):
        raise ValueError("d muss 1 oder -1 sein")
    p = Decimal(str(p))
    if p <= 0:
        raise ValueError("p muss > 0 sein")
    sl = p * (1 - d * SL)
    tp = p * (1 + d * TP)
    for i, (ms, price) in enumerate(prints):
        x = Decimal(str(price))
        kind = None
        if d * (x - sl) <= 0:
            kind = "sl"
        elif d * (x - tp) >= 0:
            kind = "tp"
        if kind is None:
            continue
        for j in range(i + 1, len(prints)):
            if prints[j][0] >= ms + DELAY_MS:
                return (i, kind, j)
        return (i, kind, None)
    return None

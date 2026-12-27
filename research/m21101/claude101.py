"""Unabhängige Prüfung der Zeitbeiträge (M21.101), nur stdlib."""
import math
from numbers import Real

FACTORS = 3  # Kern, Signal, Ausführung


def effects(values):
    """Mittlere absolute Effekte (Kern, Signal, Ausführung).

    values: 8 endliche Endwerte in der Reihenfolge 000,001,...,111
    (Kern ist das höchstwertige Bit). Je Faktor 4 gepaarte Differenzen.
    """
    try:
        vals = list(values)
    except TypeError:
        raise ValueError("values muss iterierbar sein") from None
    if len(vals) != 2 ** FACTORS:
        raise ValueError("genau 8 Werte erforderlich")
    for v in vals:
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
            raise ValueError("Werte müssen endliche Zahlen sein")
    out = []
    for bit in range(FACTORS - 1, -1, -1):
        m = 1 << bit
        diffs = [abs(vals[i | m] - vals[i]) for i in range(8) if not i & m]
        out.append(math.fsum(diffs) / 4)
    return tuple(out)

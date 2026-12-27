"""M20.166: unabhängige Pfadprüfung (nur stdlib, synthetisch)."""
import math
from numbers import Real

N = 96
STEP = 15


def describe(values):
    """Liefert (Maximum, Minuten zum ersten Maximum, längste positive Serie in Minuten, letzter Wert).

    values: genau 96 endliche Nettozahlen, je eine pro Viertelstunde nach Einstieg.
    Eine Null oder ein negativer Wert beendet eine Serie. Ungültig: ValueError.
    """
    try:
        vals = list(values)
    except TypeError:
        raise ValueError("values muss iterierbar sein")
    if len(vals) != N:
        raise ValueError("genau 96 Werte erforderlich")
    for v in vals:
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
            raise ValueError("Werte müssen endliche Zahlen sein")
    best = max(vals)
    first = vals.index(best)
    run = longest = 0
    for v in vals:
        run = run + 1 if v > 0 else 0
        longest = max(longest, run)
    return (best, (first + 1) * STEP, longest * STEP, vals[-1])

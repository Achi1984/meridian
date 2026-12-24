"""Referenz: Restsumme nach Entfernung der größten Einzelgewinne (M15.58)."""
import math
from numbers import Real


def residual(nets, k):
    """Summe von nets nach Entfernen der k größten strikt positiven Werte.

    Verluste und Nullwerte bleiben erhalten. Gibt es weniger als k positive
    Werte, werden alle positiven entfernt. k muss eine nichtnegative ganze
    Zahl sein, alle Werte müssen endliche reelle Zahlen sein.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k muss eine nichtnegative ganze Zahl sein")
    values = list(nets)
    for v in values:
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
            raise ValueError("nets muss endliche Zahlen enthalten")
    positives = sorted((v for v in values if v > 0), reverse=True)
    removed = positives[:k]
    kept = list(values)
    for v in removed:
        kept.remove(v)
    return math.fsum(kept)

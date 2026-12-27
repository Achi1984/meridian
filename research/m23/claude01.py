"""Zerlegung der Differenz zweier Nettogewinn-Summen in Frequenz und Ertrag."""
import math
from numbers import Real


def _check(x):
    if not isinstance(x, (list, tuple)) or not x:
        raise ValueError("Liste darf nicht leer sein")
    for v in x:
        if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v):
            raise ValueError("Werte müssen endliche Zahlen sein")


def split(a, b):
    """Gibt (Frequenzbeitrag, Ertragsbeitrag) mit Summe sum(a)-sum(b) zurück."""
    _check(a)
    _check(b)
    ma = math.fsum(a) / len(a)
    mb = math.fsum(b) / len(b)
    freq = (len(a) - len(b)) * (ma + mb) / 2
    ertrag = (ma - mb) * (len(a) + len(b)) / 2
    return (freq, ertrag)

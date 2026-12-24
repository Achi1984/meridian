"""Kontrollrechnung Kursklassen: ordnet last/first einer Klasse 0-3 zu."""
import math


def band(first, last):
    """0 für last/first<0.5, 1 für <1, 2 für <1.5, sonst 3.

    first und last müssen positive endliche Zahlen sein, sonst ValueError.
    """
    for v in (first, last):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"ungültiger Preis: {v!r}")
        if not math.isfinite(v) or v <= 0:
            raise ValueError(f"ungültiger Preis: {v!r}")
    ratio = last / first
    if not math.isfinite(ratio) or ratio <= 0:
        raise ValueError("ungültiges Verhältnis")
    if ratio < 0.5:
        return 0
    if ratio < 1:
        return 1
    if ratio < 1.5:
        return 2
    return 3

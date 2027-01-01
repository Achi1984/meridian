"""Kelly-Gegenrechnung (QT60, #3481): Referenzimplementierung, nur Standardbibliothek.

Maximiert G(f) = sum(log(1 + f*r)) fuer f in [0, 1] ueber die Ableitung
G'(f) = sum(r / (1 + f*r)) und Bisektion. G ist konkav, G' faellt streng,
sobald ein r != 0 vorkommt.
"""
import math

ITERATIONS = 200


def _validate(returns):
    if isinstance(returns, (str, bytes)):
        raise ValueError("returns muss eine Liste von Zahlen sein")
    try:
        values = list(returns)
    except TypeError:
        raise ValueError("returns muss eine Liste von Zahlen sein") from None
    if not values:
        raise ValueError("returns darf nicht leer sein")
    for r in values:
        if isinstance(r, bool) or not isinstance(r, (int, float)):
            raise ValueError("ungueltige Rendite: %r" % (r,))
        if not math.isfinite(r) or r <= -1:
            raise ValueError("Rendite muss endlich und > -1 sein: %r" % (r,))
    return [float(r) for r in values]


def _derivative(values, f):
    return sum(r / (1.0 + f * r) for r in values)


def fraction(returns):
    """Kelly-Anteil f in [0, 1] fuer Netto-Dezimalrenditen (0.02 = +2 %)."""
    values = _validate(returns)
    if all(r == 0 for r in values):
        return 0.0
    if _derivative(values, 0.0) <= 0:
        return 0.0
    if _derivative(values, 1.0) >= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(ITERATIONS):
        mid = (lo + hi) / 2.0
        if _derivative(values, mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0

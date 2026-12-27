"""Unabhängige Gewinn- und Verlustrechnung (M20.82, #2940). Nur stdlib."""
import math


def stats(pnls):
    """Liefert (n_positive, n_negative, n_zero, sum_positive, sum_negative_signed, net).

    Nullen werden separat gezählt. sum_negative_signed ist die (negative) Summe
    der Verluste. Nicht endliche Werte lösen ValueError aus.
    """
    pos, neg, n_zero = [], [], 0
    for x in pnls:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError(f"Nettoergebnis nicht endlich: {x!r}")
        if x > 0:
            pos.append(x)
        elif x < 0:
            neg.append(x)
        else:
            n_zero += 1
    sp = math.fsum(pos)
    sn = math.fsum(neg)
    return (len(pos), len(neg), n_zero, sp, sn, math.fsum(pos + neg))

"""Referenzimplementierung: Umschichtung auf Zielgewichte NACH Gebühren (QT120, #3498).

Nur Standardbibliothek. Gebühr proportional zum Umsatz (Kauf und Verkauf).
Gesucht wird der Gesamtwert T nach Gebühr mit
    T + fee * sum|w_i*T - v_i| = V,   V = sum(v) + cash.
Die linke Seite ist streng steigend (Steigung >= 1 - fee*sum(w) > 0),
daher genügt Bisektion auf [0, V].
"""
import math


def rebalance(values, cash, weights, fee):
    """Gibt (neue Werte, neues Cash, Gebühr) zurück."""
    values = list(values)
    weights = list(weights)
    if len(values) != len(weights):
        raise ValueError("values und weights müssen gleich lang sein")
    for x in values + [cash, fee] + weights:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError("nur endliche Zahlen erlaubt")
    if any(v < 0 for v in values):
        raise ValueError("values müssen >= 0 sein")
    if cash < 0:
        raise ValueError("cash muss >= 0 sein")
    if any(w < 0 for w in weights) or sum(weights) > 1 + 1e-12:
        raise ValueError("weights müssen >= 0 sein und Summe <= 1 haben")
    if not 0 <= fee < 1:
        raise ValueError("fee muss in [0, 1) liegen")

    total = sum(values) + cash
    if total == 0:
        return [0.0] * len(values), 0.0, 0.0

    def g(t):
        return t + fee * sum(abs(w * t - v) for w, v in zip(weights, values)) - total

    lo, hi = 0.0, total  # g(lo) <= 0 <= g(hi)
    for _ in range(200):
        mid = (lo + hi) / 2
        if g(mid) > 0:
            hi = mid
        else:
            lo = mid
        if hi - lo <= total * 1e-16:
            break
    t = (lo + hi) / 2
    new_values = [w * t for w in weights]
    fee_paid = fee * sum(abs(n - v) for n, v in zip(new_values, values))
    new_cash = max(0.0, total - sum(new_values) - fee_paid)
    return new_values, new_cash, fee_paid

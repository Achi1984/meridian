"""Unabhängige Referenz für Trendqualität (M21.51). Nur stdlib."""
import math
import numbers

N_PRICES = 21


def signal(prices):
    """Gibt (Trendqualität, Gesamtrendite, annualisierte Volatilität) zurück."""
    try:
        values = list(prices)
    except TypeError as exc:
        raise ValueError("prices muss eine Folge sein") from exc
    if len(values) != N_PRICES:
        raise ValueError("genau 21 Preise erforderlich")
    for p in values:
        if isinstance(p, bool) or not isinstance(p, numbers.Real):
            raise ValueError("Preis ist keine reelle Zahl")
        if not math.isfinite(p) or p <= 0:
            raise ValueError("Preis muss positiv und endlich sein")
    values = [float(p) for p in values]
    logs = [math.log(b / a) for a, b in zip(values, values[1:])]
    denom = math.fsum(abs(x) for x in logs)
    quality = 0.0 if denom == 0 else math.fsum(logs) / denom
    simple = [b / a - 1.0 for a, b in zip(values, values[1:])]
    total = values[-1] / values[0] - 1.0
    mean = math.fsum(simple) / len(simple)
    var = math.fsum((r - mean) ** 2 for r in simple) / (len(simple) - 1)
    return (quality, total, math.sqrt(var) * math.sqrt(252))

"""PF50 · Referenz für verzögertes Viertel-Kelly (#3611)."""

MIN_CASES = 30
KELLY_FRACTION = 0.25
MAX_WEIGHT = 0.03


def weight(returns):
    """Gewicht aus bereits abgeschlossenen Netto-Nominalrenditen (Dezimalform).

    Unter 30 Fällen 0, sonst max(0, min(0.03, 0.25 * mean(r) / mean(r*r))).
    Bei Nullnenner 0.
    """
    r = list(returns)
    n = len(r)
    if n < MIN_CASES:
        return 0.0
    m1 = sum(r) / n
    m2 = sum(x * x for x in r) / n
    if m2 == 0:
        return 0.0
    return max(0.0, min(MAX_WEIGHT, KELLY_FRACTION * m1 / m2))

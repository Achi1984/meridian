"""RE104 Risikogleichheit: Skalierungsfaktoren für zwei Portfolios."""
import math

TAGE = 252


def _vol(renditen):
    werte = [float(x) for x in renditen]
    if len(werte) != TAGE:
        raise ValueError(f"{TAGE} Tagesrenditen erwartet, erhalten: {len(werte)}")
    if not all(math.isfinite(x) for x in werte):
        raise ValueError("Renditen müssen endlich sein")
    mittel = math.fsum(werte) / len(werte)
    var = math.fsum((x - mittel) ** 2 for x in werte) / (len(werte) - 1)
    return math.sqrt(var)


def factors(a, b):
    """Liefert (Ziel/Volatilität A, Ziel/Volatilität B).

    Volatilität = Stichprobenstandardabweichung (n-1) der Tagesrenditen.
    Gemeinsames Ziel ist die kleinere der beiden Volatilitäten.
    Bei Volatilität 0 wird ValueError ausgelöst.
    """
    va, vb = _vol(a), _vol(b)
    if va == 0 or vb == 0:
        raise ValueError("Volatilität null")
    ziel = min(va, vb)
    return ziel / va, ziel / vb

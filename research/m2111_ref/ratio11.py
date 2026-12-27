"""M21.11 Referenz: Verhältnis aus mittlerer absoluter Rendite und Kosten."""
import math
from numbers import Real

N_PRICES = 21


def _num(x):
    if isinstance(x, bool) or not isinstance(x, Real):
        raise ValueError("Preis muss eine Zahl sein")
    x = float(x)
    if not math.isfinite(x) or x <= 0:
        raise ValueError("Preis muss positiv und endlich sein")
    return x


def ratio(prices, btc, mult):
    if not isinstance(btc, bool):
        raise ValueError("btc muss bool sein")
    if isinstance(mult, bool) or not isinstance(mult, int) or mult not in (1, 2):
        raise ValueError("mult muss 1 oder 2 sein")
    try:
        p = [_num(x) for x in prices]
    except TypeError:
        raise ValueError("prices muss iterierbar sein")
    if len(p) != N_PRICES:
        raise ValueError("genau 21 Preise erforderlich")
    mean = sum(abs(b / a - 1) for a, b in zip(p, p[1:])) / (N_PRICES - 1)
    cost = 0.001 if btc else 0.0003 + 0.35 / 250
    return mean / (2 * mult * cost)

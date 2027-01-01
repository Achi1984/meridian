"""Referenz der Positionsgröße für WLD (Guide460, #3719)."""
import math

N_CLOSES = 49
WINDOW = 24


def _pstdev(xs):
    m = math.fsum(xs) / len(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / len(xs))


def size(closes):
    """Höhe aus genau 49 positiven Schlusskursen.

    48 einfache Renditen, sigma = Populationsstandardabweichung,
    Höhe = min(100, 0.5 / sigma), bei sigma == 0 genau 100.
    Halbiert, wenn die letzten 24 Renditen eine höhere
    Populationsstandardabweichung haben als die 24 davor.
    """
    closes = list(closes)
    if len(closes) != N_CLOSES:
        raise ValueError("genau 49 Schlusskurse erforderlich")
    for c in closes:
        if isinstance(c, bool) or not isinstance(c, (int, float)) \
                or not math.isfinite(c) or c <= 0:
            raise ValueError("Schlusskurse müssen positiv und endlich sein")
    rets = [closes[i] / closes[i - 1] - 1.0 for i in range(1, N_CLOSES)]
    sigma = _pstdev(rets)
    height = 100.0 if sigma == 0 else min(100.0, 0.5 / sigma)
    if _pstdev(rets[-WINDOW:]) > _pstdev(rets[:WINDOW]):
        height /= 2
    return height

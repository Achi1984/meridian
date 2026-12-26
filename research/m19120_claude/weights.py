"""Unabhängige Gewichtungsreferenz M19.120 (nur Python-Standardbibliothek)."""
import math

WINDOW = 13
MIN_SHARE, MAX_SHARE = 0.25, 0.75


def _check(name, xs):
    if not isinstance(xs, (list, tuple)):
        raise TypeError(f"{name} muss eine Liste sein")
    for x in xs:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise TypeError(f"{name}: ungültiger Wert {x!r}")
        if not math.isfinite(x):
            raise ValueError(f"{name}: Wert nicht endlich: {x!r}")


def _std(xs):
    m = math.fsum(xs) / len(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def _corr(a, b):
    ma, mb = math.fsum(a) / len(a), math.fsum(b) / len(b)
    cov = math.fsum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = math.fsum((x - ma) ** 2 for x in a)
    vb = math.fsum((y - mb) ** 2 for y in b)
    return cov / math.sqrt(va * vb)


def weights(a, b):
    """Anteile (A, B) aus Netto-PnL je abgeschlossener UTC-Woche, chronologisch."""
    _check("a", a)
    _check("b", b)
    if len(a) != len(b):
        raise ValueError("a und b müssen gleich lang sein")
    if len(a) < WINDOW:
        return (0.5, 0.5)
    a, b = list(a[-WINDOW:]), list(b[-WINDOW:])
    if len(set(a)) == 1 or len(set(b)) == 1:
        return (0.5, 0.5)
    sa, sb = _std(a), _std(b)
    total = sa + sb
    if not math.isfinite(total) or total == 0:
        return (0.5, 0.5)
    share_a = min(MAX_SHARE, max(MIN_SHARE, sb / total))
    share_b = 1 - share_a
    if _corr(a, b) > 0.5:
        share_a, share_b = share_a / 2, share_b / 2
    return (share_a, share_b)

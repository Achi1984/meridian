"""Guide260 · Viertel-Kelly (#3660). Unabhängige Referenzfunktion."""

MIN_N = 30
SHRINK = 30
KELLY_FACTOR = 0.25
CAP = 0.10


def fraction(xs):
    """Viertel-Kelly-Anteil aus einfachen Netto-Nominalrenditen, begrenzt auf [0, 0.10]."""
    xs = list(xs)
    n = len(xs)
    if n < MIN_N:
        return 0.0
    m2 = sum(x * x for x in xs) / n
    if m2 == 0:
        return 0.0
    f = KELLY_FACTOR * (sum(xs) / n) / m2 * n / (n + SHRINK)
    return min(CAP, max(0.0, f))

"""Exakter zweiseitiger Vorzeichentest (Binomial, p=0.5)."""
from math import comb, isnan


def sign_p(values):
    """p-Wert des Vorzeichentests für numerische Differenzen.

    Nullen und NaN werden ignoriert. Zweiseitig: doppelter kleinerer Rand,
    höchstens 1.0. Ohne gültige Differenzen: None.
    """
    pos = neg = 0
    for v in values:
        if isnan(v) or v == 0:
            continue
        if v > 0:
            pos += 1
        else:
            neg += 1
    n = pos + neg
    if n == 0:
        return None
    k = min(pos, neg)
    tail = sum(comb(n, i) for i in range(k + 1))  # ganzzahlig, exakt
    return min(1.0, 2 * tail / 2**n)

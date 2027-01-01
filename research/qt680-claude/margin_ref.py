"""Marginreferenz QT679 (#3807). Nur isolierte Forschung, Standardbibliothek."""


def breach(side, entry, mark, leverage, cost):
    """True, falls die Marge die Schwelle erreicht oder unterschreitet.

    side: +1 (Long) oder -1 (Short); cost als Anteil des Startnominals.
    Bedingung: 1/leverage + side*(mark/entry-1) - cost <= 0.005*mark/entry
    """
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    if entry <= 0 or mark <= 0 or leverage <= 0:
        raise ValueError("entry, mark und leverage müssen positiv sein")
    ratio = mark / entry
    return 1 / leverage + side * (ratio - 1) - cost <= 0.005 * ratio

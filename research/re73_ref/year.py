"""RE73: Kontrolle der Jahresbeiträge (Leave-one-year-out), nur stdlib."""


def _chain(returns):
    total = 1.0
    for r in returns:
        total *= 1.0 + r
    return total - 1.0


def omit(a, b):
    """Differenzen der verketteten Gesamtrenditen a minus b.

    Für jedes Jahr i werden beide Listen ohne Jahr i verkettet; das Ergebnis
    enthält je Jahr eine Differenz, in der Reihenfolge der Eingabe.
    """
    if len(a) != len(b):
        raise ValueError("a und b müssen gleich lang sein")
    return [
        _chain(a[:i] + a[i + 1:]) - _chain(b[:i] + b[i + 1:])
        for i in range(len(a))
    ]

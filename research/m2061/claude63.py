"""Unabhängige Losverteilung (M20.63): ganzzahlig, ohne Gleitkomma."""


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} muss int sein")
    if value < 0:
        raise ValueError(f"{name} darf nicht negativ sein")


def allocate(a, b, limit):
    """Verteilt `limit` Lose auf die Anfragen a und b.

    Passt die Summe ins Limit, gilt (a, b). Sonst proportional nach der
    Methode der größten Reste; bei Gleichstand erhält a das Los zuerst.
    """
    _check("a", a)
    _check("b", b)
    _check("limit", limit)
    total = a + b
    if total <= limit:
        return (a, b)
    # total > limit >= 0, also total > 0
    qa, ra = divmod(a * limit, total)
    qb, rb = divmod(b * limit, total)
    rest = limit - qa - qb
    # rest ist 0 oder 1, da ra + rb ein Vielfaches von total unter 2*total ist
    if rest:
        if ra >= rb:
            qa += 1
        else:
            qb += 1
    return (qa, qb)

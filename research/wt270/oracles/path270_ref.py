"""Referenz: größte günstige/ungünstige Kursbewegung relativ zum Einstieg."""


def excursion(p, d, prices):
    """Return (mfe, mae) als nichtnegative Bruchteile von p.

    p: Einstiegspreis > 0; d: +1 (long) oder -1 (short);
    prices: nichtleere chronologische Liste positiver Preise.
    """
    if not p > 0:
        raise ValueError("p muss > 0 sein")
    if d not in (1, -1):
        raise ValueError("d muss +1 oder -1 sein")
    if not prices:
        raise ValueError("prices darf nicht leer sein")
    mfe = 0.0
    mae = 0.0
    for x in prices:
        if not x > 0:
            raise ValueError("Preise müssen positiv sein")
        move = d * (x - p) / p
        if move > mfe:
            mfe = move
        if -move > mae:
            mae = -move
    return (mfe, mae)


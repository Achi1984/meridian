"""Tape-Referenz: Ausführung gegen eine chronologische Liste von (Preis, Menge)."""


def take(rows, target, quote):
    """Summiert Zeilen bis zum Ziel, die letzte Zeile anteilig.

    rows: chronologische Liste (Preis, Menge). target: Geld wenn quote=True,
    sonst Stück. Rückgabe (Stück, Geld). Reicht die Liste nicht, wird alles genommen.
    """
    if target <= 0:
        return (0.0, 0.0)
    qty = 0.0
    money = 0.0
    for price, size in rows:
        if price <= 0 or size <= 0:
            continue
        if quote:
            remaining = target - money
            value = price * size
            if value >= remaining:
                qty += remaining / price
                money = target
                break
        else:
            remaining = target - qty
            if size >= remaining:
                qty = target
                money += remaining * price
                break
        qty += size
        money += price * size
    return (qty, money)

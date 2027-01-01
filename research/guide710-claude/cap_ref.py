"""Unabhängige Referenz für den Guide710-Risikodeckel (#3829)."""


def allocate(events, cap):
    """Gibt die Indizes der akzeptierten Ereignisse zurück.

    events: chronologisch, Tupel (start, end, coin, size), coin WLD oder SOL,
    size > 0. Vor jedem Einstieg werden alle Positionen mit end <= start
    freigegeben. Je Coin höchstens eine Position. Ein Einstieg wird übersprungen,
    wenn der Coin aktiv ist oder die volle size die Summe über cap hebt.
    """
    active = {}  # coin -> (end, size)
    accepted = []
    for i, (start, end, coin, size) in enumerate(events):
        if coin not in ("WLD", "SOL"):
            raise ValueError(f"unbekannter Coin: {coin}")
        if size <= 0:
            raise ValueError("size muss positiv sein")
        active = {c: p for c, p in active.items() if p[0] > start}
        if coin in active:
            continue
        if sum(p[1] for p in active.values()) + size > cap:
            continue
        active[coin] = (end, size)
        accepted.append(i)
    return accepted

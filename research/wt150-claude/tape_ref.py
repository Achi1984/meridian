"""Referenz: erste Ausführung eines Limits im Einzeltransaktions-Tape (nur Standardbibliothek)."""

WINDOW_START_MS = 1000
WINDOW_END_MS = 900000  # exklusiv


def first_fill(d, limit, prints):
    """d=1 Long, d=-1 Short. prints: chronologisch (ms ab Balkenbeginn, Preis, is_buyer_maker).

    Nur Prints in [1000, 900000) zählen. Der erste Print darin muss bei Long strikt über,
    bei Short strikt unter dem Limit liegen, sonst None. Ausführung: Long erster Print strikt
    unter Limit mit is_buyer_maker True, Short strikt darüber mit is_buyer_maker False.
    Rückgabe: ms ab Balkenbeginn oder None.
    """
    if d not in (1, -1):
        raise ValueError("d muss 1 oder -1 sein")
    window = [p for p in prints if WINDOW_START_MS <= p[0] < WINDOW_END_MS]
    if not window:
        return None
    first_price = window[0][1]
    if d == 1:
        if not first_price > limit:
            return None
        for ms, price, maker in window:
            if price < limit and maker is True:
                return ms
    else:
        if not first_price < limit:
            return None
        for ms, price, maker in window:
            if price > limit and maker is False:
                return ms
    return None

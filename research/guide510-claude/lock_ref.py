"""Guide510 · Referenz für einen bereits aktivierten Schutzstopp (#3738)."""


def hit(side, entry, level, opening, high, low):
    """Ausstiegspreis des Schutzstopps oder None.

    side +1 Long / -1 Short, level 0 (Break-even) oder 0.01.
    Stopp bei entry*(1+side*level). Lücke durch den Stopp: schlechteres Open.
    Keine Zielprüfung.
    """
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    if level not in (0, 0.01):
        raise ValueError("level muss 0 oder 0.01 sein")
    stop = entry * (1 + side * level)
    if side == 1:
        if opening <= stop:
            return opening
        if low <= stop:
            return stop
    else:
        if opening >= stop:
            return opening
        if high >= stop:
            return stop
    return None

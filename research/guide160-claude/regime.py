"""Guide160 · GT-Regimegewicht (#3638). Unabhängige Funktion ohne Abhängigkeiten."""


def weight(state, dist):
    """Gibt das Tupel (hart, halb) zurück.

    state: int -1, 0 oder 1 (kein bool). dist: bool.
    Bei state == -1 und dist == False: (0, 0.5), sonst (1, 1).
    """
    if isinstance(state, bool) or not isinstance(state, int) or state not in (-1, 0, 1):
        raise ValueError(f"state muss -1, 0 oder 1 sein, erhalten: {state!r}")
    if not isinstance(dist, bool):
        raise ValueError(f"dist muss bool sein, erhalten: {dist!r}")
    if state == -1 and not dist:
        return (0, 0.5)
    return (1, 1)

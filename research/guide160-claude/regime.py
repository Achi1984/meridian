"""Guide160 · GT Regimegewicht (#3638)."""


def weight(state, dist):
    """Gibt (hart, halb) zurück: (0, 0.5) bei state == -1 und dist False, sonst (1, 1).

    state muss die ganze Zahl -1, 0 oder 1 sein, dist ein bool.
    """
    if isinstance(state, bool) or not isinstance(state, int) or state not in (-1, 0, 1):
        raise ValueError(f"state muss -1, 0 oder 1 sein: {state!r}")
    if not isinstance(dist, bool):
        raise ValueError(f"dist muss bool sein: {dist!r}")
    if state == -1 and not dist:
        return (0, 0.5)
    return (1, 1)

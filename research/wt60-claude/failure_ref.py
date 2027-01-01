"""Rückkehr in die ursprüngliche Spanne nach einem Ausbruch (WT44, #3731)."""

from math import isnan

MAX_CANDLES = 4


def failure(closes, low, high, direction):
    """Erster 1-basierter Index eines Schlusskurses in [low, high] innerhalb
    der ersten vier Folgekerzen, sonst None.

    direction: 1 = Long-Ausbruch, -1 = Short-Ausbruch. Ein Sprung über die
    ganze Spanne landet außerhalb von [low, high] und zählt daher nicht.
    """
    if direction not in (1, -1):
        raise ValueError("direction muss 1 oder -1 sein")
    if isnan(low) or isnan(high) or low > high:
        raise ValueError("ungültige Grenzen")
    for i, close in enumerate(list(closes)[:MAX_CANDLES], start=1):
        if low <= close <= high:  # NaN ist nie in der Spanne
            return i
    return None

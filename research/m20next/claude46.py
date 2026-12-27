"""Unabhängige Gewichtsfolge M20.46 (#2930). Nur stdlib, keine Daten."""
import math

WINDOW = 200
UP, DOWN, MID = 1.0, 0.25, 0.5
BAND = 0.02
STEP = 0.25


def weights(closes):
    """Gewicht für den Folgetag je Index ab dem ersten vollständigen Fenster."""
    values = list(closes)
    for c in values:
        if isinstance(c, bool) or not isinstance(c, (int, float)) \
                or not math.isfinite(c) or c <= 0:
            raise ValueError("closes müssen positive endliche Zahlen sein")
    out = []
    w = 1.0
    for i in range(WINDOW - 1, len(values)):
        mean = sum(values[i - WINDOW + 1:i + 1]) / WINDOW
        last = values[i]
        if last > (1 + BAND) * mean:
            target = UP
        elif last < (1 - BAND) * mean:
            target = DOWN
        else:
            target = MID
        w += max(-STEP, min(STEP, target - w))
        out.append(w)
    return out

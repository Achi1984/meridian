"""RE84-85: Risikostufen und Wiedereinstieg (synthetisch, nur stdlib)."""

WINDOWS = (50, 100, 200)
STEP = 0.25


def _target(closes, i):
    below = 0
    for n in WINDOWS:
        sma = sum(closes[i - n + 1:i + 1]) / n
        if closes[i] < sma:
            below += 1
    return 1.0 - STEP * below


def levels(closes, months, gradual):
    """Gewicht je Signalabend. Reduzierung sofort; Erhöhung gradual um
    höchstens 0.25 je Intervall, sonst nur an Position 0,12,24,... direkt auf Ziel."""
    weight = 1.0
    out = []
    for pos, i in enumerate(months):
        target = _target(closes, i)
        if target < weight:
            weight = target
        elif target > weight:
            if gradual:
                weight = min(target, weight + STEP)
            elif pos % 12 == 0:
                weight = target
        out.append(weight)
    return out

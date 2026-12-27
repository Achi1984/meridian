"""Unabhängige Signalreferenz RE57/RE58 (#2803). Nur stdlib, keine Kursbeschaffung.

signals(closes, breadth) -> Liste pro Tag mit (sma200, ausbruch, sma200_breite).
Signal gilt am Schluss des jeweiligen Tages; Handel frühestens am nächsten Open.
"""

SMA_N = 200
ENTRY_N = 20
EXIT_N = 10
BREADTH_MIN = 0.5


def signals(closes, breadth):
    if len(breadth) != len(closes):
        raise ValueError("breadth und closes müssen gleich lang sein")
    out = []
    held = False
    for i, c in enumerate(closes):
        # SMA200 inkl. heute, strikt über dem Mittel; vorher False
        sma = False
        if i + 1 >= SMA_N:
            sma = c > sum(closes[i + 1 - SMA_N:i + 1]) / SMA_N
        # Ausbruch: Einstieg strikt über Max der 20 Vortage, Ausstieg strikt unter Min der 10 Vortage
        if held:
            if i >= EXIT_N and c < min(closes[i - EXIT_N:i]):
                held = False
        elif i >= ENTRY_N and c > max(closes[i - ENTRY_N:i]):
            held = True
        b = breadth[i]
        wide = sma and b is not None and b >= BREADTH_MIN
        out.append((sma, held, wide))
    return out

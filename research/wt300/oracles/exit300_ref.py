"""Unabhängige Ausstiegsreferenz WT297 (Gegenprüfung zu #3894). Offline, reine Python-Funktion."""

STOP = 0.015
TARGET = 0.025
TRIGGER = 0.015
PROTECT_LEVEL = 0.005


def exit_ref(bars, d, protect):
    """bars: Liste (open, high, low) ab Einstieg; Einstieg zum Open von Bar 0.

    d=+1 Long, d=-1 Short. Rückgabe (nullbasierter Exitindex, Exitpreis) oder None.
    """
    if d not in (1, -1) or not bars:
        return None
    p = bars[0][0]

    def lvl(x):
        return p * (1 + d * x)

    target = lvl(TARGET)
    trigger = lvl(TRIGGER)
    stop = lvl(-STOP)
    protected = lvl(PROTECT_LEVEL)
    armed = False  # Schutzstop ab dem Folgebalken aktiv

    for i, (o, h, l) in enumerate(bars):
        cur_stop = protected if armed else stop
        if i >= 1:
            if d * (o - cur_stop) <= 0:  # ungünstiger Gap: Exit zum Open
                return i, o
            if d * (o - target) >= 0:  # günstiger Gap: höchstens Ziel
                return i, target
        worst, best = (l, h) if d == 1 else (h, l)
        if d * (worst - cur_stop) <= 0:  # Stop vor Ziel
            return i, cur_stop
        if d * (best - target) >= 0:
            return i, target
        if protect and d * (best - trigger) >= 0:
            armed = True
    return None


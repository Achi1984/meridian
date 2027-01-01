"""RE78 Marktphasenfilter: Ausbruch/Ausstieg mit 200er-Mittel-Filter (stdlib)."""


def targets(closes, delay):
    """Zielposition (0/1) zur Eröffnung je Tag.

    Signal am Schluss von Tag i, wirksam zur Eröffnung von Tag i+delay.
    Aktiv bei schlussbasiertem Ausbruch über das Maximum der vorigen 20
    Schlusskurse, inaktiv bei Schluss unter dem Minimum der vorigen 10,
    sonst Zustand fortführen. Position nur, wenn zusätzlich der Schluss
    strikt über dem 200er Mittel (inkl. Signalabend) liegt. Vorlauf 0:
    ohne volle Fenster kein Signal.
    """
    if delay not in (1, 2):
        raise ValueError("delay muss 1 oder 2 sein")
    closes = list(closes)
    for c in closes:
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not c > 0:
            raise ValueError("Schlusskurse müssen positiv sein")
    n = len(closes)
    signal = [0] * n
    active = False
    for i in range(n):
        c = closes[i]
        if i >= 20 and c > max(closes[i - 20:i]):
            active = True
        elif i >= 10 and c < min(closes[i - 10:i]):
            active = False
        if active and i >= 199 and c > sum(closes[i - 199:i + 1]) / 200:
            signal[i] = 1
    return [0] * min(delay, n) + signal[:max(n - delay, 0)]

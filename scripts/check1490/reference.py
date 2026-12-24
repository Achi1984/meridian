"""Unabhängige Referenz für die 10-Prozent-Stopprüfung (nur synthetisch)."""



def stop(entry, side, bars):
    """Erste Stopp-Berührung: (Stundenindex ab 0, schlechterer Preis) oder None.

    side +1 Long, -1 Short; bars: Liste von (open, high, low, close).
    Bei Lücke über den Stopp hinaus gilt der Open, sonst der Stopppreis.
    """
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    level = entry * 9 / 10 if side == 1 else entry * 11 / 10  # exakter als 1 ± 0.1
    for i, (o, h, l, c) in enumerate(bars):
        if side == 1 and l <= level:
            return (i, min(level, o))
        if side == -1 and h >= level:
            return (i, max(level, o))
    return None

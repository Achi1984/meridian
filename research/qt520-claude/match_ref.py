"""QT519 · unabhängiges Referenz-Matching (nur Forschung, Standardbibliothek)."""


def match(day, pullback, losses):
    """Zeitstempel des Verlusts an einem anderen Tag mit kleinster absoluter
    Rücklaufdifferenz; bei Gleichstand der lexikografisch früheste. Sonst None.
    """
    best = None  # (differenz, zeitstempel)
    for ts, pb in losses:
        if ts[:10] == day:
            continue
        cand = (abs(pb - pullback), ts)
        if best is None or cand < best:
            best = cand
    return None if best is None else best[1]

"""Referenzfunktion rms für QT639 (#3766). Nur Standardbibliothek, isolierte Forschung."""
import math


def rms(pairs):
    """Wurzel des Mittels der quadrierten Gewichte aller Gruppen mit fills > 0.

    pairs: Liste von (weight, fills), weight float 0..0.25, fills int >= 0.
    Gruppen mit fills == 0 zählen nicht, Nullgewicht mit fills > 0 zählt.
    Leere Auswahl ergibt 0.0. Ungültige Eingabe wirft ValueError.
    """
    try:
        items = list(pairs)
    except TypeError:
        raise ValueError("pairs muss iterierbar sein")
    total = 0.0
    n = 0
    for item in items:
        try:
            weight, fills = item
        except (TypeError, ValueError):
            raise ValueError("jedes Paar braucht (weight, fills)")
        if isinstance(fills, bool) or not isinstance(fills, int) or fills < 0:
            raise ValueError("fills muss int >= 0 sein")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise ValueError("weight muss eine Zahl sein")
        weight = float(weight)
        if not math.isfinite(weight) or weight < 0.0 or weight > 0.25:
            raise ValueError("weight muss in 0..0.25 liegen")
        if fills > 0:
            total += weight * weight
            n += 1
    return math.sqrt(total / n) if n else 0.0

"""Unabhängige Referenz: Schluss- und Körperprüfung einer Kerze."""
from decimal import Decimal


def _d(x):
    if isinstance(x, bool):
        raise ValueError("ungültiger Wert")
    return Decimal(str(x)) if isinstance(x, float) else Decimal(x)


def flags(side, o, h, l, c):
    """Liefert (schluss_nicht_im_aeusseren_viertel, koerper_unter_halber_spanne).

    side +1 = Long (äußeres Viertel oben), -1 = Short (unten).
    Bei Grenzgleichheit jeweils False. Dezimal gerechnet, damit Grenzfälle
    wie 0.1 exakt bleiben.
    """
    if side not in (1, -1) or isinstance(side, bool):
        raise ValueError("side muss +1 oder -1 sein")
    o, h, l, c = _d(o), _d(h), _d(l), _d(c)
    if not all(v.is_finite() for v in (o, h, l, c)):
        raise ValueError("Werte müssen endlich sein")
    span = h - l
    if span <= 0 or not (l <= o <= h) or not (l <= c <= h):
        raise ValueError("ungültige Kerze")
    dist = (h - c) if side == 1 else (c - l)  # Abstand zum Extrem in Handelsrichtung
    return (4 * dist > span, 2 * abs(c - o) < span)

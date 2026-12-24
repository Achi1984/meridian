"""Unabhängige Referenz: OI-Rückgang relativ zum Volumen (M14.72, Refs #2447)."""
import math

SCHWELLE = -0.10


def _gueltig(x):
    if x is None or isinstance(x, bool):
        return False
    try:
        return math.isfinite(x) and x > 0
    except TypeError:
        return False


def _funding_positiv(funding):
    if funding is None or isinstance(funding, bool):
        return None
    try:
        if not math.isfinite(funding):
            return None
        return funding > 0
    except TypeError:
        return None


def blocks(oi65, oi5, volume, funding):
    """Gibt (absolut, relativ) als zwei bool zurück."""
    fund = _funding_positiv(funding)
    if fund is None or not _gueltig(oi65) or not _gueltig(oi5):
        return (False, False)
    erste = bool(oi5 <= oi65 and fund)
    zweite = False
    if _gueltig(volume):
        zweite = bool((oi5 - oi65) / volume <= SCHWELLE and fund)
    return (erste, zweite)

"""Unabhängige Größenreferenz (M13.66–67). Nur Standardbibliothek, keine Datenzugriffe."""
import math
import statistics

MIN_NOMINAL = 5.0
WINDOW = 60
LIQUID_SHARE = 0.01
MODES = ("liquid", "weekly", "both")


def _finite(x):
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def _liquid(raw, volumes):
    """0.0 wenn die Umsätze fehlen, nicht genau 60 sind oder ungültig/negativ sind."""
    try:
        vols = list(volumes)
    except TypeError:
        return 0.0
    if len(vols) != WINDOW or not all(_finite(v) and v >= 0 for v in vols):
        return 0.0
    return min(raw, LIQUID_SHARE * min(vols[-1], statistics.median(vols)))


def size(raw, volumes, count, mode):
    """USDT-Nominal; unter 5 USDT (oder bei ungültigem raw) immer 0."""
    if mode not in MODES:
        raise ValueError(f"mode muss in {MODES} liegen: {mode!r}")
    if not _finite(raw) or raw <= 0:
        return 0.0
    result = raw
    if mode in ("liquid", "both"):
        result = min(result, _liquid(raw, volumes))
    if mode in ("weekly", "both"):
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"count muss ganze Zahl >= 0 sein: {count!r}")
        result = min(result, raw * 0.5 ** count)
    return result if result >= MIN_NOMINAL else 0.0

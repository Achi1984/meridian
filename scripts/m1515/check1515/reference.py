"""Unabhängige Referenzprüfung der Signale (M15.12, Refs #2471)."""
import math


def _preis(name, wert):
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) \
            or not math.isfinite(wert) or wert <= 0:
        raise ValueError(f"{name} muss ein positiver Preis sein: {wert!r}")


def _anteil(name, wert):
    if wert is None:
        return
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) \
            or not math.isfinite(wert) or not 0 <= wert <= 1:
        raise ValueError(f"{name} muss None oder zwischen 0 und 1 liegen: {wert!r}")


def signals(o1, o7, o21, o29, prior, recent):
    """Gibt (o29 < o1, recent < prior, o7 >= 1.2*o1 and o29 < o21 and recent < prior) zurück.

    Fehlt prior oder recent (None), sind die letzten beiden Werte None.
    """
    for name, wert in (("o1", o1), ("o7", o7), ("o21", o21), ("o29", o29)):
        _preis(name, wert)
    _anteil("prior", prior)
    _anteil("recent", recent)
    erstes = o29 < o1
    if prior is None or recent is None:
        return (erstes, None, None)
    zweites = recent < prior
    drittes = o7 >= 1.2 * o1 and o29 < o21 and zweites
    return (erstes, zweites, drittes)

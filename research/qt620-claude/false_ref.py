"""QT619 · unabhängige Fehlausbruchskontrolle (#3749). Nur isolierte Forschung."""
from math import isfinite

WINDOW = 20


def _preis(wert, name):
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise TypeError(f"{name} muss eine Zahl sein")
    if not isfinite(wert) or wert <= 0:
        raise ValueError(f"{name} muss positiv und endlich sein")
    return float(wert)


def failed(highs, high, close):
    """True, wenn das Signalhoch das Maximum der 20 vorherigen Hochs übertrifft,
    der Signalschluss aber höchstens auf diesem Maximum endet."""
    if isinstance(highs, (str, bytes)):
        raise TypeError("highs muss eine Liste von Preisen sein")
    werte = list(highs)
    if len(werte) != WINDOW:
        raise ValueError(f"highs braucht genau {WINDOW} Werte")
    ref = max(_preis(h, "highs") for h in werte)
    hoch = _preis(high, "high")
    schluss = _preis(close, "close")
    return hoch > ref and schluss <= ref

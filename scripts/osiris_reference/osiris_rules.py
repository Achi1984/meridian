"""Unabhängige Referenzauswertung für OS01/OS02 (synthetisch, ohne Netzzugriff).

Annahme zum Aufbau (aus dem Auftrag, nicht live geprüft): Antwort von
/v1/metrics/{symbol} (Binance, 5m) hat je Familie ein Objekt mit "timestamp"
(ms) und den Feldern, z. B. {"volsurge": {"timestamp": ..., "SCORE": ...}}.
Ergebnis je Regel: True, False oder None (unbekannt).
"""
import math

MAX_AGE_MS = 90000  # Alter 0..90000 inklusive

# Regel -> Liste (Familie, Feld, Vergleich)
RULES = {
    "OS01": [("volsurge", "SCORE", lambda v: v >= 1), ("trades", "FLOW", lambda v: v > 0)],
    "OS02": [
        ("movers", "PCT_5M", lambda v: v > 0),
        ("trades", "FLOW", lambda v: v > 0),
        ("liquidations", "SHORT_5M", lambda v: v > 0),
    ],
}


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return float(x) if math.isfinite(x) else None


def read_field(metrics, now_ms, family, field):
    """Wert oder None, wenn fehlend, nicht endlich oder veraltet."""
    now = _num(now_ms)
    fam = metrics.get(family) if isinstance(metrics, dict) else None
    if now is None or not isinstance(fam, dict):
        return None
    ts = _num(fam.get("timestamp"))
    if ts is None or not 0 <= now - ts <= MAX_AGE_MS:
        return None
    return _num(fam.get(field))


def evaluate(rule, metrics, now_ms):
    """True/False/None. Eine sicher falsche Bedingung ergibt False,
    sonst bei irgendeiner unbekannten Bedingung None."""
    unknown = False
    for family, field, test in RULES[rule]:
        v = read_field(metrics, now_ms, family, field)
        if v is None:
            unknown = True
        elif not test(v):
            return False
    return None if unknown else True

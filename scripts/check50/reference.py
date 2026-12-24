"""Referenz für M13.46 (Tiefenlimit) und M13.48 (Halbierungsauslöser).

Nur Standardbibliothek, keine Datenzugriffe.
"""
import math

MIN_NOTIONAL = 5.0
DEPTH_SHARE = 0.01
FUNDING_LIMIT = -0.005


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return float(x) if math.isfinite(x) else None


def depth_size(amount, depth):
    """min(amount, 1% der kleineren ±1%-Buchseite); 0 bei ungültig oder < 5."""
    a, d = _num(amount), _num(depth)
    if a is None or d is None or a <= 0 or d <= 0:
        return 0
    size = min(a, DEPTH_SHARE * d)
    return size if size >= MIN_NOTIONAL else 0


def trigger(carry, squeeze, end):
    """Erste Halbierung: (Minute, 'funding'|'squeeze') oder (None, None).

    carry: kumulierte Fundinganteile je Minute ab 0 (Anteil am Anfangsnominal).
    Funding löst aus, sobald carry <= -0,5%; ausgeführt eine Minute später.
    squeeze: bereits ausführbare Minute oder None. Gleichstand: Funding.
    Stopp/Ende hat Vorrang: Ausführung nur bei Minute < end.
    """
    cands = []
    for m, c in enumerate(carry or []):
        v = _num(c)
        if v is not None and v <= FUNDING_LIMIT:
            cands.append((m + 1, 0, "funding"))
            break
    s = _num(squeeze)
    if s is not None and s >= 0:
        cands.append((int(s), 1, "squeeze"))
    e = _num(end)
    cands = [c for c in cands if e is None or c[0] < e]
    if not cands:
        return (None, None)
    m, _, why = min(cands)
    return (m, why)

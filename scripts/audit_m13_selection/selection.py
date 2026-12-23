"""Offline-Referenz für M13.11–12 (#2349): Sortierung und Guard. Nur Standardbibliothek."""
import math


def _num(v):
    """Gibt float zurück, oder None bei fehlend, NaN, Inf oder nicht numerisch."""
    if v is None or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def select(rows, rank, guard):
    """Liste von Coin-Namen. Kein Positionslimit.

    guard: schließt fehlendes/NaN OI oder Funding sowie (oi>0 und fundingBP<0) aus.
    rank: positive Tiefe absteigend zuerst; fehlend, NaN oder <=0 zuletzt;
    Gleichstand alphabetisch. Ohne rank rein alphabetisch.
    """
    kept = []
    for r in rows:
        if guard:
            oi, fb = _num(r.get("oi")), _num(r.get("fundingBP"))
            if oi is None or fb is None or (oi > 0 and fb < 0):
                continue
        kept.append(r)
    if not rank:
        return sorted(r["coin"] for r in kept)

    def key(r):
        d = _num(r.get("depth"))
        if d is None or d <= 0:
            return (1, 0.0, r["coin"])
        return (0, -d, r["coin"])

    return [r["coin"] for r in sorted(kept, key=key)]

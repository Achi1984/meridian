"""M18.29 Referenzimplementierung (unabhaengige Gegenpruefung zu #2594).

Nur Standardbibliothek. Keine Daten, keine Orders, keine Konten.

Annahmen (aus dem Auftragstext abgeleitet):
- btc, eth, market, peer sind einfache Renditen im selben Fenster [T-h, T]
  wie r (Coin, Altcoin-Korb bzw. Mittel der zehn Nachbarn als market/peer).
- breadth = B(T), prior = B(T-h), jeweils Anteil in 0..1 (50 % = 0,5).
- Erholung: prior < 0,5 und breadth >= 0,5.
"""
from decimal import Decimal

HALF = Decimal("0.5")


def classify(r, r0, btc, eth, market, peer, breadth, prior):
    """Gibt (score, label) zurueck.

    label: "missing" bei jeder Luecke (score None); "outside" ohne Erholung;
    bei Erholung "control" (score >= 0), "sell" (r < 0 nach r0 > 0),
    "none" (sonst r <= 0) oder "bounce" (r > 0).
    """
    if any(x is None for x in (r, r0, btc, eth, market, peer, breadth, prior)):
        return None, "missing"
    score = sum((r - b for b in (btc, eth, market, peer)), Decimal(0)) / 4
    if not (prior < HALF and breadth >= HALF):
        return score, "outside"
    if score >= 0:
        return score, "control"
    if r < 0 and r0 > 0:
        return score, "sell"
    if r <= 0:
        return score, "none"
    return score, "bounce"


def order(rows, recovery):
    """rows: Liste (symbol, score). Rueckgabe: Symbole in Rangfolge.

    Nur bei recovery: kleinster Score zuerst, None zuletzt, Gleichstand
    alphabetisch. Sonst alphabetisch.
    """
    if recovery:
        key = lambda row: (row[1] is None, row[1] if row[1] is not None else 0, row[0])
    else:
        key = lambda row: row[0]
    return [s for s, _ in sorted(rows, key=key)]


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte in Eingabereihenfolge."""
    m = len(p)
    idx = sorted(range(m), key=lambda i: p[i])
    out = [None] * m
    run = 0
    for rank, i in enumerate(idx):
        run = max(run, min(1, (m - rank) * p[i]))
        out[i] = run
    return out

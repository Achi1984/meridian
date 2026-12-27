"""GB18: unabhängige Auswahlkontrolle (nur synthetische Daten, stdlib)."""
import math


def choose(rows):
    """rows: Liste (symbol, coin15, btc15, eth15), einfache 15-Minuten-Renditen
    einer Minute. Gibt das Symbol mit kleinstem coin15 - (btc15+eth15)/2 zurück,
    bei Gleichstand das alphabetisch erste. ValueError bei leerer Liste oder
    nicht endlichen Werten."""
    rows = list(rows)
    if not rows:
        raise ValueError("keine Zeilen")
    best = None
    for row in rows:
        symbol, coin, btc, eth = row
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (coin, btc, eth)):
            raise ValueError(f"nicht endliche Rendite bei {symbol}")
        key = (coin - (btc + eth) / 2, symbol)
        if best is None or key < best:
            best = key
    return best[1]

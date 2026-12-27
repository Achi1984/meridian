"""RE111 Gegenprüfung: Zielbeträge der Paper-Replay-Modelle RE102/RE103.

Nur synthetisch, nur stdlib, kein API-Zugriff.
"""

START_USD = 1000
STUFEN = (0.25, 0.5, 0.75, 1)
MODELLE = ("RE102", "RE103")
ASSETS = ("SPY", "QQQ", "GLD", "BTC")


def _stufe(name, wert):
    if isinstance(wert, bool) or wert not in STUFEN:
        raise ValueError(f"{name} muss aus {STUFEN} stammen: {wert!r}")
    return wert


def targets(model, q, bread, trend):
    """Liefert [SPY, QQQ, GLD, BTC] als Zielbeträge in USD bei 1000 USD Start."""
    if model not in MODELLE:
        raise ValueError(f"Unbekanntes Modell: {model!r}")
    _stufe("q", q)
    _stufe("bread", bread)
    if isinstance(trend, bool) or trend not in (0, 1):
        raise ValueError(f"trend muss 0 oder 1 sein: {trend!r}")
    aktien = START_USD * 0.95 / 3
    btc = START_USD * 0.05
    if model == "RE102":
        fa, fb = bread, bread
    else:
        fa, fb = q, trend
    return [aktien * fa, aktien * fa, aktien * fa, btc * fb]

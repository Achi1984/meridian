"""Unabhängige Referenz für PF173 (#3913). Keine Meridian-Imports.

Annahmen (Auftrag lässt offen):
- Realisiertes Netto = Summe (gross - cost) tatsächlich gefüllter Zeilen, nach
  Halbierung, je Coin; Tag = UTC-Tag von end. Miss liefert kein Ergebnis.
- Fenster: die 30 UTC-Tage vor dem UTC-Tag von start (abgeschlossene Tage).
- Geblockte Zeilen belegen nichts und zählen nicht. Miss belegt seine
  (ggf. halbierte) size bis start+60 und wird nicht ausgegeben.
"""

DAY = 86400
MAX_SIZE = 100


def replay(rows):
    order = sorted(rows, key=lambda r: (r["start"], 0 if r["coin"] == "WLD" else 1))
    occupied = []  # (release, coin, size)
    results = {"WLD": [], "SOL": []}  # (end, net)
    fills = []
    for r in order:
        s, coin = r["start"], r["coin"]
        other = "SOL" if coin == "WLD" else "WLD"
        hi = s - s % DAY
        lo = hi - 30 * DAY

        def net(c):
            return sum(n for e, n in results[c] if lo <= e < hi)

        factor = 0.5 if net(coin) < net(other) else 1.0
        size = r["size"] * factor
        occupied = [o for o in occupied if o[0] > s]
        if any(o[1] == coin for o in occupied):
            continue
        if sum(o[2] for o in occupied) + size > MAX_SIZE:
            continue
        if r["kind"] == "miss":
            occupied.append((s + 60, coin, size))
            continue
        occupied.append((r["end"], coin, size))
        results[coin].append((r["end"], (r["gross"] - r["cost"]) * factor))
        fills.append((s, coin, size))
    return fills

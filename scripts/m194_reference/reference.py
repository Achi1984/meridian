"""Unabhängige Offline-Referenz (M19.38, Refs #2620) für die ALGO-Regel.

Nur Python-Standardbibliothek, keine Daten, keine Netzzugriffe, keine Orders.

Annahmen und Grenzen (bewusst nicht stillschweigend ergänzt):
- Index i läuft von 100 bis len(b)-17; Ausstieg b[i+16] muss existieren.
- Median über b[i-97:i-1] (Python-Slice, 96 Bars, ohne b[i-1]).
- Nach dem Ausstieg ist der Platz sofort frei: der nächste Einstieg darf
  im selben Bar i+16 stattfinden.
- Lücken in den Zeitstempeln werden NICHT geprüft; Bars gelten nach Index
  als 15m-Folge. Lückenhafte Daten verfälschen Fenster und Haltedauer.
- Funding: Zeitpunkte t mit entry_ms < t <= exit_ms. Preis ist der open des
  Bars mit time == t, sonst der des letzten Bars davor (Näherung).
- Einstieg und Ausstieg zum open ohne Slippage, Gebühr = bps/10000 je Seite
  auf das Nominal (nicht auf den Ausstiegswert).
- Läuft die Balance auf <= 0, endet die Simulation.
- Kein Nachweis einer Strategie; reine Rechenreferenz.
"""
from statistics import median

START = 1000.0
CAP = 1000.0
HOLD = 16
FIRST = 100


def _signal(b, i, perp, spot):
    p = b[i - 1]
    vols = [x["volume"] for x in b[i - 97:i - 1]]
    if p["volume"] < 1.5 * median(vols):
        return 0
    pf, sf = perp[i - 1], spot[i - 1]
    if pf is None or sf is None:
        return 0
    ref = b[i - 4]["open"]
    if (p["high"] >= 1.02 * ref and p["close"] < p["open"]
            and p["close"] <= 0.995 * p["high"] and pf > 0.5 and sf <= 0.5):
        return 1
    if (p["low"] <= 0.98 * ref and p["close"] > p["open"]
            and p["close"] >= 1.005 * p["low"] and pf < 0.5 and sf >= 0.5):
        return -1
    return 0


def simulate(b, rates, spot, perp, mode="both", bps=0.0):
    """Liefert Liste (entry_ms, exit_ms, side, net)."""
    if mode not in ("long", "short", "both"):
        raise ValueError("mode")
    if spot is None or perp is None:
        return []
    allowed = {"long": (1,), "short": (-1,), "both": (1, -1)}[mode]
    out, bal, i = [], START, FIRST
    by_time = {x["time"]: x["open"] for x in b}
    times = sorted(by_time)
    while i + HOLD < len(b) and bal > 0:
        if i - 1 >= len(spot) or i - 1 >= len(perp):
            break
        side = _signal(b, i, perp, spot)
        if side not in allowed:
            i += 1
            continue
        e, x = b[i], b[i + HOLD]
        notional = min(CAP, bal)
        qty = notional / e["open"]
        pnl = side * qty * (x["open"] - e["open"])
        fund = 0.0
        for t, r in rates.items():
            if e["time"] < t <= x["time"]:
                px = by_time.get(t)
                if px is None:
                    prev = [u for u in times if u <= t]
                    px = by_time[prev[-1]]
                fund += -side * qty * px * r
        net = pnl + fund - 2 * notional * bps / 10000
        bal += net
        out.append((e["time"], x["time"], side, net))
        i += HOLD
    return out

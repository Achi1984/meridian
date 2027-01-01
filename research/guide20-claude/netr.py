"""Unabhängige Netto-R-Abrechnung (nur Standardbibliothek).

Netto-R = (side*(exit-entry) + funding - cost*(entry+exit)) / (abs(entry-stop) + 0.0016*entry)

side: +1 Long, -1 Short. funding: signierter Cashflow je Einheit
(positiv = erhalten, negativ = gezahlt). cost: Satz je Seite.
Der Nenner enthält stets 0.0016*entry als feste Kostenreserve, unabhängig vom cost-Satz.
"""

COST_BASE = 0.0008
COST_HIGH = 0.0016
SLIPPAGE_EXTRA = 0.0014  # Aufschlag für dreifache Slippage
RESERVE = 0.0016


def _side(side):
    if side in (1, "long", "Long", "LONG"):
        return 1
    if side in (-1, "short", "Short", "SHORT"):
        return -1
    raise ValueError("side muss Long/+1 oder Short/-1 sein")


def net_r(side, entry, exit, stop, funding=0.0, cost=COST_BASE):
    s = _side(side)
    if entry <= 0 or exit <= 0 or stop <= 0:
        raise ValueError("Preise müssen positiv sein")
    if cost < 0:
        raise ValueError("cost darf nicht negativ sein")
    if s == 1 and stop >= entry:
        raise ValueError("Long: stop muss unter entry liegen")
    if s == -1 and stop <= entry:
        raise ValueError("Short: stop muss über entry liegen")
    denom = abs(entry - stop) + RESERVE * entry
    return (s * (exit - entry) + funding - cost * (entry + exit)) / denom


def cost_stress(side, entry, exit, stop, funding=0.0):
    """Netto-R unter vier Kostenannahmen; Stress = Satz + 0.0014."""
    rates = {
        "0.0008": COST_BASE,
        "0.0016": COST_HIGH,
        "0.0008+slip": COST_BASE + SLIPPAGE_EXTRA,
        "0.0016+slip": COST_HIGH + SLIPPAGE_EXTRA,
    }
    return {k: net_r(side, entry, exit, stop, funding, c) for k, c in rates.items()}

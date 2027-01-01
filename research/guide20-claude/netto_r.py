"""Unabhängige Netto-R-Abrechnung (nur Standardbibliothek).

R = (side*(exit-entry) + funding - cost*(entry+exit)) / (abs(entry-stop) + 0.0016*entry)

side: +1 Long, -1 Short. funding: signierter Cashflow in Preiseinheiten
(positiv = erhalten, negativ = gezahlt). cost: Satz je Seite.
Der Nenner enthält immer 0.0016*entry, unabhängig vom Kostenszenario.
"""

SIDES = {"long": 1, "short": -1}
COST_BASE = 0.0008
COST_HIGH = 0.0016
SLIPPAGE_EXTRA = 0.0014  # Zuschlag für dreifache Slippage, je Seite
DENOM_COST = 0.0016


def _side(side):
    if isinstance(side, str):
        if side.lower() not in SIDES:
            raise ValueError("side muss long oder short sein")
        return SIDES[side.lower()]
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    return side


def net_r(side, entry, exit, stop, funding=0.0, cost=COST_BASE):
    s = _side(side)
    if entry <= 0 or exit <= 0 or stop <= 0:
        raise ValueError("Preise müssen positiv sein")
    if cost < 0:
        raise ValueError("cost darf nicht negativ sein")
    risk = abs(entry - stop) + DENOM_COST * entry
    return (s * (exit - entry) + funding - cost * (entry + exit)) / risk


def cost_stress(side, entry, exit, stop, funding=0.0):
    """Netto-R für 0.0008, 0.0016 und 0.0016+0.0014 (dreifache Slippage)."""
    return {
        "cost_0.0008": net_r(side, entry, exit, stop, funding, COST_BASE),
        "cost_0.0016": net_r(side, entry, exit, stop, funding, COST_HIGH),
        "cost_0.0016_slip3": net_r(
            side, entry, exit, stop, funding, COST_HIGH + SLIPPAGE_EXTRA
        ),
    }

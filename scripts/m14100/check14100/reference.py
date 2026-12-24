"""Unabhängige Referenz für das Squeeze-Veto (nur synthetische Eingaben)."""
import math


def _finite(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    return math.isfinite(x)


def veto(change, volume, average, oi, funding):
    """None bei fehlendem/nicht endlichem Wert, sonst True ab drei erfüllten Kriterien."""
    values = (change, volume, average, oi, funding)
    if not all(_finite(v) for v in values):
        return None
    hits = (change > 0, volume > average, oi > 0, funding < 0)
    return sum(hits) >= 3

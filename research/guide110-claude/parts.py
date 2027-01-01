"""GT110 · Unabhängige Verlustzerlegung in R (nur Standardbibliothek)."""
import math

FEE_BUFFER = 0.0016


def _num(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{name} muss eine endliche Zahl sein")
    return float(v)


def parts(side, entry, exit, stop, funding, bp):
    """Liefert (Preisbeitrag, Fundingbeitrag, Kostenbeitrag) in R.

    R-Nenner: abs(entry-stop) + 0.0016*entry.
    Preis: long (exit-entry), short (entry-exit).
    Funding: signierter Cashflow in Preiseinheiten (Zufluss positiv).
    Kosten: bp je Seite auf Ein- und Ausstiegswert, negativ (<= 0).
    """
    if side not in ("long", "short"):
        raise ValueError("side muss 'long' oder 'short' sein")
    entry, exit, stop = _num("entry", entry), _num("exit", exit), _num("stop", stop)
    funding, bp = _num("funding", funding), _num("bp", bp)
    if entry <= 0 or exit <= 0 or stop <= 0:
        raise ValueError("entry, exit und stop müssen positiv sein")
    if bp < 0:
        raise ValueError("bp darf nicht negativ sein")
    if side == "long" and stop >= entry or side == "short" and stop <= entry:
        raise ValueError("stop liegt auf der falschen Seite des Einstiegs")
    denom = abs(entry - stop) + FEE_BUFFER * entry
    move = exit - entry if side == "long" else entry - exit
    cost = -(bp / 1e4) * (entry + exit)
    return (move / denom, funding / denom, cost / denom)

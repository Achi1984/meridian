"""Unabhängige Kostenrechnung (M14.10). Nur Standardbibliothek."""
import math


def reconcile(initial, equity, realized, open_net):
    """Rest = equity - initial - realized - open_net (USDT).

    realized und open_net sind bereits netto (Gebühren, Funding enthalten);
    es wird nichts doppelt abgezogen. Nicht endliche Eingaben -> ValueError.
    """
    values = (initial, equity, realized, open_net)
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("alle Eingaben müssen endliche Zahlen sein")
    return float(equity - initial - realized - open_net)

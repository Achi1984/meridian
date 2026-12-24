"""Unabhängige Zerlegung der Ergebnisdifferenz zweier Trade-Mengen."""
from math import fsum


def decompose(base, variant):
    """Zerlegt variant minus base (Trade-ID -> Netto-USDT).

    removed: negative Summe der nur in base vorkommenden Trades
    added:   Summe der nur in variant vorkommenden Trades
    resized: Nettodifferenz der gemeinsamen Trades
    delta:   Summe(variant) minus Summe(base)
    """
    removed = -fsum(v for k, v in base.items() if k not in variant)
    added = fsum(v for k, v in variant.items() if k not in base)
    resized = fsum(variant[k] - base[k] for k in base if k in variant)
    delta = fsum(variant.values()) - fsum(base.values())
    return {"removed": removed, "added": added, "resized": resized, "delta": delta}

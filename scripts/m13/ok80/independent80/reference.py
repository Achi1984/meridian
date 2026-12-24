"""Unabhängige Tiefenreferenz: Durchschnittspreis für den Kauf von qty Kontrakten."""
import math

MAX_LEVELS = 20


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} muss eine Zahl sein")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} muss positiv und endlich sein")
    return value


def sweep(asks, qty):
    """Gibt (Gesamtpreis/Menge, genutzte Stufen) zurück, None bei zu geringer Tiefe.

    asks: höchstens 20 Paare (price, contracts), Preis strikt aufsteigend.
    """
    _positive(qty, "qty")
    try:
        levels = list(asks)
    except TypeError:
        raise ValueError("asks muss eine Liste sein") from None
    if len(levels) > MAX_LEVELS:
        raise ValueError("höchstens 20 Stufen erlaubt")
    prev = None
    parsed = []
    for level in levels:
        try:
            price, contracts = level
        except (TypeError, ValueError):
            raise ValueError("jede Stufe muss ein Paar sein") from None
        _positive(price, "price")
        _positive(contracts, "contracts")
        if prev is not None and price <= prev:
            raise ValueError("Preise müssen strikt aufsteigend sein")
        prev = price
        parsed.append((price, contracts))

    remaining = qty
    total = 0.0
    used = 0
    for price, contracts in parsed:
        take = min(remaining, contracts)
        total += take * price
        remaining -= take
        used += 1
        if remaining <= 0:
            return total / qty, used
    return None

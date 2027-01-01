"""Unabhängige Referenz der Kostenrechnung (WS04, #2892). Nur stdlib."""

MAX_STEP = 0.25


def step(weights, target, returns, fee=0.001):
    """Ein Tag. weights/target/returns: Listen je Asset, Cash implizit (1 - Summe).

    Je Asset wird die Änderung auf +-0.25 begrenzt, Verkäufe laufen zuerst,
    Käufe werden proportional auf das nach Verkauf und Kosten verfügbare Cash
    begrenzt. Gebühr = fee * absoluter Umsatz, vom Cash abgezogen.
    Rückgabe: (Tagesrendite nach Kosten, Endgewichte nach Drift).
    """
    n = len(weights)
    if not (len(target) == n and len(returns) == n):
        raise ValueError("Listen müssen gleich lang sein")
    deltas = [max(-MAX_STEP, min(MAX_STEP, t - w)) for w, t in zip(weights, target)]
    sells = [-d if d < 0 else 0.0 for d in deltas]
    buys = [d if d > 0 else 0.0 for d in deltas]
    sold = sum(sells)
    cash = 1.0 - sum(weights)
    cash += sold - fee * sold
    want = sum(buys)
    scale = 1.0
    if want > 0:
        scale = max(0.0, min(1.0, cash / (want * (1.0 + fee))))
    buys = [b * scale for b in buys]
    bought = sum(buys)
    cash -= bought * (1.0 + fee)
    new = [w - s + b for w, s, b in zip(weights, sells, buys)]
    values = [x * (1.0 + r) for x, r in zip(new, returns)]
    total = cash + sum(values)
    if total == 0:
        raise ZeroDivisionError("Portfolio-Wert ist null")
    return total - 1.0, [v / total for v in values]

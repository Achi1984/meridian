"""Unabhängige Referenz der Kostenrechnung (WS04). Nur Standardbibliothek.

step(weights, target, returns, fee) -> (Tagesrendite nach Kosten, Endgewichte nach Drift)
Cash ist implizit: 1 - sum(weights). Das Portfolio hat zu Beginn den Wert 1.
"""

MAX_MOVE = 0.25


def step(weights, target, returns, fee=0.001):
    if not (len(weights) == len(target) == len(returns)):
        raise ValueError("Längen von weights, target und returns müssen gleich sein")
    cash = 1.0 - sum(weights)
    deltas = [max(-MAX_MOVE, min(MAX_MOVE, t - w)) for w, t in zip(weights, target)]

    # Verkäufe zuerst: Erlös ins Cash, Gebühr auf den Umsatz davon abziehen.
    sells = [min(-d, w) if d < 0 else 0.0 for d, w in zip(deltas, weights)]
    sold = sum(sells)
    cash += sold - fee * sold
    fees = fee * sold

    # Käufe proportional begrenzen: Kauf plus Gebühr darf das Cash nicht übersteigen.
    buys = [d if d > 0 else 0.0 for d in deltas]
    wanted = sum(buys)
    if wanted > 0:
        scale = min(1.0, max(cash, 0.0) / (wanted * (1.0 + fee)))
        buys = [b * scale for b in buys]
    bought = sum(buys)
    cash -= bought * (1.0 + fee)
    fees += fee * bought

    new = [w - s + b for w, s, b in zip(weights, sells, buys)]
    values = [x * (1.0 + r) for x, r in zip(new, returns)]
    nav = sum(values) + cash
    if nav <= 0:
        return nav - 1.0, [0.0] * len(new)
    return nav - 1.0, [v / nav for v in values]

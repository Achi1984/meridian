"""Guide410 · Unabhängige Referenz für die Ausstiegsdifferenz (#3698).

delta = PnL(früher Ausstieg) - PnL(normaler Ausstieg) in USDT, Einstieg identisch.

Annahmen (Auftrag lässt Einzelheiten offen):
- side: "long" oder "short" (auch "buy"/"sell", Groß-/Kleinschreibung egal).
- entry: Einstiegspreis, exit: normaler Ausstiegspreis, early: früher Ausstiegspreis.
- size: Einstiegsnominal in USDT, Menge in Coins = size / entry.
- funding, carry: je ein Paar (normal, früh) signierter Zahlungen in USDT je Coin
  (positiv = erhalten, negativ = gezahlt). Ein einzelner Zahlenwert gilt für beide Fälle.
- bp: Kosten in Basispunkten je Seite auf den Ausführungspreis (Einstieg und Ausstieg).
"""


def _side_sign(side):
    s = str(side).strip().lower()
    if s in ("long", "buy"):
        return 1.0
    if s in ("short", "sell"):
        return -1.0
    raise ValueError(f"unbekannte Seite: {side!r}")


def _pair(value, name):
    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError(f"{name} braucht (normal, früh)")
        return float(value[0]), float(value[1])
    return float(value), float(value)


def _pnl(sign, entry, exit_price, qty, payment_per_coin, bp):
    gross = sign * (exit_price - entry) * qty
    costs = qty * (entry + exit_price) * bp / 10000.0
    return gross + payment_per_coin * qty - costs


def delta(side, entry, exit, early, funding, carry, size, bp):
    sign = _side_sign(side)
    entry, exit_, early, size, bp = (float(x) for x in (entry, exit, early, size, bp))
    if entry <= 0 or exit_ <= 0 or early <= 0:
        raise ValueError("Preise müssen positiv sein")
    if size < 0 or bp < 0:
        raise ValueError("size und bp dürfen nicht negativ sein")
    qty = size / entry
    f_norm, f_early = _pair(funding, "funding")
    c_norm, c_early = _pair(carry, "carry")
    normal = _pnl(sign, entry, exit_, qty, f_norm + c_norm, bp)
    fruh = _pnl(sign, entry, early, qty, f_early + c_early, bp)
    return fruh - normal

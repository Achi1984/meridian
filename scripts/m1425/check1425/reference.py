"""Unabhängige Netto-Gegenrechnung für einen Perpetual-Trade (Standardbibliothek)."""

NOTIONAL = 1000.0


def pnl(side, entry, exit_price, funding, fee):
    """Netto-PnL in USDT bei 1000 USDT Einsatz.

    side: 1 (Long) oder -1 (Short).
    funding: summierte Fundingzahlungen für Long in USDT (positiv = bezahlt);
        ein Short erhält das Gegenteil.
    fee: Dezimalgebühr je Seite auf den tatsächlichen Umsatz
        (Einstieg 1000, Ausstieg 1000 * exit/entry).
    """
    if side not in (1, -1):
        raise ValueError("side muss 1 oder -1 sein")
    if entry <= 0 or exit_price <= 0:
        raise ValueError("Preise müssen positiv sein")
    ratio = exit_price / entry
    gross = side * NOTIONAL * (ratio - 1.0)
    fees = fee * NOTIONAL * (1.0 + ratio)
    return gross - side * funding - fees

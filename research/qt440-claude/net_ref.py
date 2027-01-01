"""Unabhängige Referenz für den Netto-PnL eines linearen Futures (QT439, #3632)."""


def net(side, entry, exit, notional, paid, entry_bp, exit_bp):
    """Netto-PnL in USDT.

    side: +1 long, -1 short. notional: USDT beim Einstieg (Menge = notional/entry,
    konstant). paid: vorzeichenbehafteter gezahlter Funding-Betrag (positiv = gezahlt,
    negativ = erhalten). Gebühren je Seite auf das jeweilige Nominal.
    """
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    if entry <= 0 or exit <= 0:
        raise ValueError("Preise müssen positiv sein")
    qty = notional / entry
    gross = side * qty * (exit - entry)
    fee_in = notional * entry_bp / 1e4
    fee_out = qty * exit * exit_bp / 1e4
    return gross - paid - fee_in - fee_out

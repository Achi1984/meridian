"""Unabhängige Referenzabrechnung für einen Short (RE49, #2795). Nur stdlib."""


def pnl(cash, entry, exit, bp, start_ms, end_ms, events):
    """Netto-PnL eines Shorts in Quote-Währung.

    Menge = cash / (entry * (1 + bp/10000)); die Einstiegsreserve ist also
    im Nennwert berücksichtigt. bp wird je Seite auf den Nennwert berechnet
    (Gebühr plus modellierte Slippage). Funding: Ereignisse (ms, rate, price)
    mit start_ms <= ms < end_ms; Short erhält bei positiver Rate
    qty * price * rate.
    """
    if cash <= 0 or entry <= 0 or exit <= 0 or bp < 0 or end_ms < start_ms:
        raise ValueError("ungültige Eingabe")
    qty = cash / (entry * (1 + bp / 10000))
    gross = qty * (entry - exit)
    fees = qty * (entry + exit) * bp / 10000
    funding = sum(qty * price * rate
                  for ms, rate, price in events if start_ms <= ms < end_ms)
    return float(gross - fees + funding)

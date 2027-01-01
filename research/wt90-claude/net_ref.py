"""Unabhängige Referenz für die Nettorendite eines Perp-Trades (WT87, #3743).

Nur Python-Standardbibliothek, keine Rundung. Arithmetik funktioniert mit
float und mit fractions.Fraction.
"""


def net(entry, exit_price, direction, carry, cost, nominal=0.01):
    """Kontorendite als Dezimalzahl (0.001 = 0,1 % des Kapitals).

    entry, exit_price: Ein- und Ausstiegskurs (> 0).
    direction: +1 Long, -1 Short.
    carry: Liste von (Kurs, Fundingrate) aller tatsächlich gehaltenen
        Abrechnungen. Positive Rate zahlt der Long und erhält der Short.
    cost: Gebühr/Slippage dezimal je Seite auf den jeweiligen Umsatz
        (Einstieg auf entry, Ausstieg auf exit_price).
    nominal: Einsatz nominal als Anteil des Kapitals, z. B. 0.01 oder 0.015.
        Vorgabe 0.01.
    """
    if direction not in (1, -1) or isinstance(direction, bool):
        raise ValueError("direction muss +1 oder -1 sein")
    if not entry > 0 or not exit_price > 0:
        raise ValueError("Kurse müssen positiv sein")
    if cost < 0:
        raise ValueError("cost darf nicht negativ sein")
    if not nominal > 0:
        raise ValueError("nominal muss positiv sein")

    qty = nominal / entry  # Menge bei Kapital 1
    pnl = direction * (exit_price - entry) * qty
    fees = cost * (entry + exit_price) * qty
    funding = 0
    for price, rate in carry:
        if not price > 0:
            raise ValueError("Carry-Kurs muss positiv sein")
        funding -= direction * rate * price * qty
    return pnl + funding - fees

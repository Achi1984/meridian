"""Unabhängige Referenzabrechnung für Funding einer Short-Position.

Nur Standardbibliothek, keine Datenzugriffe.
"""


def funding(amount, entry_price, end_ms, partial_ms, payments):
    """Summe der Funding-Buchungen eines Shorts in USDT.

    amount: nominal USDT beim Einstieg; entry_price: Einstiegspreis.
    end_ms: Ende, partial_ms: optionale Teilschließung (beide relativ zum Einstieg).
    payments: Liste von (ms, rate, mark_price) mit 0 < ms <= end_ms.
    Menge = amount / entry_price; strikt nach partial_ms nur die Hälfte.
    Short erhält bei positiver Rate (Buchung +), zahlt bei negativer (-).
    Buchung = Menge * mark_price * rate.
    """
    if amount <= 0 or entry_price <= 0:
        raise ValueError("amount und entry_price müssen positiv sein")
    if end_ms <= 0:
        raise ValueError("end_ms muss positiv sein")
    if partial_ms is not None and not 0 <= partial_ms <= end_ms:
        raise ValueError("partial_ms muss in [0, end_ms] liegen")
    qty = amount / entry_price
    total = 0.0
    for ms, rate, mark in payments:
        if not 0 < ms <= end_ms:
            raise ValueError(f"Zeitpunkt {ms} außerhalb von (0, {end_ms}]")
        q = qty / 2 if partial_ms is not None and ms > partial_ms else qty
        total += q * mark * rate
    return total

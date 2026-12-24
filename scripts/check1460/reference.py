"""Unabhängige Referenzrechnung für einen Long mit Teilverkauf (M14.57)."""


def pnl(amount, entry, first, last, fee, funding_before, funding_after):
    """Netto-PnL in USDT eines Longs.

    amount: Einsatz in USDT zum Einstiegspreis; Stücke = amount / entry.
    Die Hälfte der Stücke wird zu ``first`` verkauft, der Rest zu ``last``.
    fee: dezimale Gebühr je Seite, auf den jeweiligen Umsatz.
    funding_before / funding_after: signierte Kosten in USDT (positiv = Kosten,
    negativ = Ertrag) für die volle ursprüngliche Position. ``funding_before``
    gilt voll (bis einschließlich erstem Verkauf), ``funding_after`` nur zur
    Hälfte, da nur noch die halbe Position läuft.
    """
    qty = amount / entry
    half = qty / 2
    brutto = half * (first - entry) + half * (last - entry)
    gebuehren = fee * amount + fee * half * first + fee * half * last
    funding = funding_before + funding_after / 2
    return float(brutto - gebuehren - funding)

"""Unabhängige Gegenrechnung der Positionshalbierung (Short), nur Standardbibliothek.

Preise sind Verhältnisse zum Einstieg (Einstieg = 1.0), die Gebühr ist ein
Bruchteil des Nominals je Seite. Funding ist kumuliert je Anfangsnominal und
für Short positiv, wenn der Short es erhält.
"""


def net(size, fee, final, funding, partial=None, funding_at_partial=None):
    """Liefert (netto, Kosten, Funding) in Einheiten von size.

    Ohne partial wird die ganze Position bei final geschlossen.
    Mit partial werden 50 % bei partial geschlossen, der Rest bei final.
    Funding bis zum Teilverkauf läuft auf die volle Menge, danach auf die halbe.
    """
    if partial is None:
        fraction = 1.0
        pnl = size * (1.0 - final)
        costs = size * fee + size * final * fee
        funding_total = size * funding
    else:
        if funding_at_partial is None:
            raise ValueError("funding_at_partial fehlt bei gesetztem partial")
        half = size / 2.0
        pnl = half * (1.0 - partial) + half * (1.0 - final)
        costs = size * fee + half * partial * fee + half * final * fee
        funding_total = size * funding_at_partial + half * (funding - funding_at_partial)
    return pnl + funding_total - costs, costs, funding_total

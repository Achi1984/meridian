"""Referenz für den Short-Nettostopp (M14.91, Refs #2459)."""

LOSS_BUDGET = 0.10
MAX_FACTOR = 1.0 + LOSS_BUDGET


def threshold(entry, credit, bps):
    """Maximaler Rückkaufpreis eines Shorts.

    Verlustbudget: 10 % des Einstiegsnominals inklusive Eintritts- und
    Austrittskosten (bps je Seite, jeweils auf das Nominal der Seite).
    credit: kumuliertes Funding als Anteil am Einstiegsnominal (negativ = Zahlung).

    Mit x = Preis/entry und c = bps/10000 gilt
    (x - 1) + c + c*x - credit <= 0.10  =>  x = (1.10 - c + credit) / (1 + c).
    Obergrenze 110 % des Einstiegs, Untergrenze 0.
    """
    if entry <= 0:
        raise ValueError("entry muss positiv sein")
    if bps < 0:
        raise ValueError("bps darf nicht negativ sein")
    c = bps / 10000.0
    factor = (MAX_FACTOR - c + credit) / (1.0 + c)
    factor = max(0.0, min(MAX_FACTOR, factor))
    return entry * factor

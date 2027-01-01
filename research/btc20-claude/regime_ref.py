"""Unabhängige Referenz für Filter- und Kostenkontrolle (BTC16-20, #3513).

Nur Standardbibliothek, reine Forschung.
"""


def states(opens):
    """Zustand NACH jeder Tageseröffnung, gleich lange Liste.

    Anfang 0. Ab Index 20: strikt größer als alle 20 vorherigen Opens -> +1,
    strikt kleiner als alle 20 vorherigen -> -1, sonst Zustand fortschreiben.
    """
    opens = list(opens)
    out = []
    state = 0
    for i, value in enumerate(opens):
        if i >= 20:
            window = opens[i - 20:i]
            if value > max(window):
                state = 1
            elif value < min(window):
                state = -1
        out.append(state)
    return out


def net(entry, exit, funding, bp):
    """Nettorendite (Dezimalzahl) eines Long bezogen auf das Einstiegsnominal.

    funding: vorzeichenbehaftete Summe in USDT je Kontrakteinheit nach
    Börsenkonvention, positiv = Long zahlt, negativ = Long erhält.
    bp: Kosten in Basispunkten je Seite auf das jeweilige Nominal
    (Einstieg auf entry, Ausstieg auf exit).
    """
    if entry <= 0 or exit <= 0:
        raise ValueError("Preise müssen positiv sein")
    gross = (exit - entry) / entry
    fund = funding / entry
    cost = bp / 10000.0 * (entry + exit) / entry
    return gross - fund - cost

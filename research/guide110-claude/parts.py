"""GT110 · Unabhängige Verlustzerlegung (Standardbibliothek).

parts(side, entry, exit, stop, funding, bp) -> (Preis, Funding, -Kosten) in R.
R-Nenner: abs(entry-stop) + 0.0016*entry. Alle Größen je Einheit Basiswert in
Preiseinheiten. funding ist der signierte Cashflow (positiv = erhalten).
bp wird je Seite auf Ein- und Ausstiegspreis erhoben (Kosten = bp/1e4*(entry+exit)).
Die Summe der drei Teile ist das Gesamtergebnis in R.
"""
from math import isfinite


def parts(side, entry, exit, stop, funding, bp):
    if side not in (1, -1) or isinstance(side, bool):
        raise ValueError('side muss 1 oder -1 sein')
    vals = (entry, exit, stop, funding, bp)
    for v in vals:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v):
            raise ValueError('Werte müssen endliche Zahlen sein')
    if entry <= 0 or exit <= 0 or stop <= 0:
        raise ValueError('Preise müssen positiv sein')
    if bp < 0:
        raise ValueError('bp darf nicht negativ sein')
    if side == 1 and stop >= entry or side == -1 and stop <= entry:
        raise ValueError('Stop liegt auf der falschen Seite des Einstiegs')
    r = abs(entry - stop) + 0.0016 * entry
    return (side * (exit - entry) / r,
            funding / r,
            -(bp / 1e4) * (entry + exit) / r)

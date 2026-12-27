"""Referenz zur Sparplanprüfung (RE132): Kennzahlen mit externen Einzahlungen."""
import math

START = 1000.0


def _check(name, xs, positive):
    out = []
    for x in xs:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError(f"{name}: ungültiger Wert {x!r}")
        if (x <= 0) if positive else (x < 0):
            raise ValueError(f"{name}: Wert außerhalb des Bereichs {x!r}")
        out.append(float(x))
    return out


def metrics(values, deposits):
    """Liefert (Gewinn in USD, zeitgewichteter Endindex, maximaler Drawdown in %).

    values: Tagesschlusswerte (>0); deposits: Einzahlungen zum Tagesbeginn (>=0).
    Start ist 1000 USD. Tagesfaktor = Schluss / (Vortagsschluss + Einzahlung).
    Gewinn = letzter Wert - 1000 - Summe der Einzahlungen.
    Index startet bei 1000; Drawdown inkl. Startwert, positiv in Prozent.
    """
    values = list(values)
    deposits = list(deposits)
    if len(values) != len(deposits) or not values:
        raise ValueError("values und deposits müssen gleich lang und nicht leer sein")
    values = _check("values", values, True)
    deposits = _check("deposits", deposits, False)

    prev = START
    index = START
    peak = START
    max_dd = 0.0
    for v, d in zip(values, deposits):
        index *= v / (prev + d)
        prev = v
        peak = max(peak, index)
        max_dd = max(max_dd, (peak - index) / peak * 100.0)
    profit = values[-1] - START - sum(deposits)
    return (profit, index, max_dd)

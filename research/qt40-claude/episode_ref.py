"""Referenz einer Verlustepisode (QT36, #3476). Nur Standardbibliothek."""
from fractions import Fraction
from math import isfinite


def episode(values):
    """Liefert (max_drawdown, peak_index, trough_index, recovery_index).

    values: nichtleere Liste positiver, endlicher Vermögensstände inkl. Startwert.
    Gleichstand beim Rückgang: frühestes Tief. Hoch: letzter Stand auf dem
    Höchstwert vor diesem Tief. Erholung: erster Index nach dem Tief mit Stand
    >= Hoch, sonst None. Ohne Rückgang: (0, 0, 0, 0).
    """
    vals = list(values)
    if not vals:
        raise ValueError("values darf nicht leer sein")
    for v in vals:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) or v <= 0:
            raise ValueError("values müssen positive endliche Zahlen sein")
    exact = [Fraction(v) for v in vals]  # exakter Vergleich, keine Rundungsgleichstände

    best = Fraction(0)
    peak_i = trough_i = 0
    run_max = exact[0]
    run_i = 0
    for i, v in enumerate(exact):
        if v >= run_max:
            run_max, run_i = v, i
        else:
            dd = (run_max - v) / run_max
            if dd > best:  # strikt: frühestes Tief bei Gleichstand
                best, peak_i, trough_i = dd, run_i, i
    if best == 0:
        return (0, 0, 0, 0)
    recovery = None
    for j in range(trough_i + 1, len(exact)):
        if exact[j] >= exact[peak_i]:
            recovery = j
            break
    return (float(best), peak_i, trough_i, recovery)

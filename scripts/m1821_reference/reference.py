"""M18.21 unabhängige Referenz: Beitragszerlegung und Holm-Korrektur.

Reine Standardbibliothek, kein Datenzugriff.
"""
from math import isfinite


def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def decompose(all_returns, selected_returns, amounts, pnls):
    """Zerlegt den realisierten Gewinn eines Eintrittstags in USDT.

    all_returns: Netto-Dezimalrenditen aller Signale des Tages (vor Platzvergabe)
    selected_returns: Dezimalrenditen der gebuchten Signale (gleiche Reihenfolge wie amounts)
    amounts: gebuchte Nominale in USDT
    pnls: tatsächlicher Netto-Gewinn je gebuchtem Trade in USDT

    Rückgabe (Tagesqualität, Auswahl, Größe, Rest); die Summe ist sum(pnls).
      Tagesqualität = sum(amounts) * mean(all_returns)
      Auswahl       = sum(amounts) * (mean(selected) - mean(all))
      Größe         = sum(amounts_i * r_i) - sum(amounts) * mean(selected)
      Rest          = sum(pnls) - sum(amounts_i * r_i)  (erzwungene Ausstiege u. a.)
    """
    if len(selected_returns) != len(amounts) or len(amounts) != len(pnls):
        raise ValueError("selected_returns, amounts und pnls müssen gleich lang sein")
    if not amounts:
        return (0.0, 0.0, 0.0, 0.0)
    if not all_returns:
        raise ValueError("all_returns darf bei gebuchten Trades nicht leer sein")
    volume = sum(amounts)
    mean_all = _mean(all_returns)
    mean_sel = _mean(selected_returns)
    quality = volume * mean_all
    selection = volume * (mean_sel - mean_all)
    weighted = sum(a * r for a, r in zip(amounts, selected_returns))
    size = weighted - volume * mean_sel
    rest = sum(pnls) - weighted
    return (quality, selection, size, rest)


def holm(p, m=160):
    """Holm-Bonferroni angepasste p-Werte in Eingabereihenfolge.

    Unbrauchbare Werte (None, NaN, <0, >1) zählen als p=1. Erwartet genau m Werte.
    """
    if len(p) != m:
        raise ValueError(f"erwartet {m} p-Werte, erhalten {len(p)}")
    clean = [x if (x is not None and isfinite(x) and 0.0 <= x <= 1.0) else 1.0 for x in p]
    order = sorted(range(m), key=lambda i: (clean[i], i))
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * clean[i]))
        adjusted[i] = running
    return adjusted

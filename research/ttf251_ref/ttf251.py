"""TTF251 Akkumulationsreferenz (unabhängige Referenz, nur stdlib).

Eingabe: genau 21 abgeschlossene Tageskerzen, älteste zuerst, je
(hoch, tief, schluss, usdt_umsatz, taker_kauf_umsatz).
Bedingungen (alle müssen gelten):
1. Umsatz der letzten 7 Tage > Umsatz der vorigen 7 Tage.
2. Spanne max(H)/min(L) der letzten 7 < Spanne der vorigen 7.
3. Kaufanteil der letzten 7 (Taker-Kauf / Umsatz) > 0,5.
4. Letzter Schluss <= Maximum der 20 vorherigen Hochs.
Gleichstand erfüllt 1, 2 und 3 nicht (strikte Vergleiche), 4 erfüllt er.
"""
import math

N = 21
WINDOW = 7


def _num(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError("Zahl erwartet: %r" % (x,))
    if not math.isfinite(x):
        raise ValueError("Wert nicht endlich: %r" % (x,))
    return float(x)


def _validate(candles):
    if isinstance(candles, (str, bytes)):
        raise ValueError("Kerzenliste erwartet")
    try:
        rows = list(candles)
    except TypeError:
        raise ValueError("Kerzenliste erwartet")
    if len(rows) != N:
        raise ValueError("genau %d Kerzen erwartet, erhalten %d" % (N, len(rows)))
    out = []
    for r in rows:
        if isinstance(r, (str, bytes)) or not hasattr(r, "__len__") or len(r) != 5:
            raise ValueError("Kerze braucht 5 Werte: %r" % (r,))
        h, l, c, v, b = (_num(x) for x in r)
        if l <= 0 or h < l or not (l <= c <= h):
            raise ValueError("inkonsistente Kerze: %r" % (r,))
        if v < 0 or b < 0 or b > v:
            raise ValueError("inkonsistenter Umsatz: %r" % (r,))
        out.append((h, l, c, v, b))
    return out


def _range(rows):
    return max(r[0] for r in rows) / min(r[1] for r in rows)


def accumulation_signal(candles):
    """Gibt True zurück, wenn alle vier Bedingungen gelten; sonst False.

    Wirft ValueError bei falschen Daten.
    """
    rows = _validate(candles)
    last = rows[-WINDOW:]
    prev = rows[-2 * WINDOW:-WINDOW]
    vol_last = sum(r[3] for r in last)
    vol_prev = sum(r[3] for r in prev)
    if not vol_last > vol_prev:
        return False
    if not _range(last) < _range(prev):
        return False
    if not sum(r[4] for r in last) > 0.5 * vol_last:
        return False
    return rows[-1][2] <= max(r[0] for r in rows[:-1])

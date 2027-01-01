"""Unabhängige Referenz für Tape-Füllung (QT599, #3727). Nur Standardbibliothek."""
import math


def fill(rows, target, quote):
    """Füllt chronologisch (Preis, Stück)-Zeilen bis zum Ziel.

    target > 0: USDT (quote=True) oder Stück (quote=False).
    Die letzte Zeile wird anteilig abgeschnitten. Bei Unterdeckung wird
    alles Vorhandene zurückgegeben. Rückgabe: (Stück, USDT).
    """
    target = float(target)
    if not math.isfinite(target) or target <= 0:
        raise ValueError("target muss endlich und > 0 sein")
    qty = 0.0
    usdt = 0.0
    for price, size in rows:
        price = float(price)
        size = float(size)
        if size <= 0:
            continue
        if quote:
            remaining = target - usdt
            notional = price * size
            if notional >= remaining:
                if price > 0:
                    qty += remaining / price
                usdt += remaining
                break
        else:
            remaining = target - qty
            if size >= remaining:
                qty += remaining
                usdt += remaining * price
                break
        qty += size
        usdt += price * size
    return qty, usdt

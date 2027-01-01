"""QT479 Gegenrechnung aggressiver Verkäufe (isolierte Forschung, nur Standardbibliothek)."""
from decimal import Decimal


def sales(rows, start_ms, limit):
    """Summe price*qty aggressiver Verkäufe (buyer_is_maker True).

    Fenster: start_ms+1000 inklusive bis start_ms+60000 exklusiv.
    Nur Trades mit price strikt unter limit (str, als Decimal verglichen).
    rows: (timestamp_ms int, price str, qty str, buyer_is_maker bool).
    """
    lim = Decimal(limit)
    lo, hi = start_ms + 1000, start_ms + 60000
    total = Decimal(0)
    for ts, price, qty, buyer_is_maker in rows:
        if buyer_is_maker is not True or not (lo <= ts < hi):
            continue
        p = Decimal(price)
        if p < lim:
            total += p * Decimal(qty)
    return total

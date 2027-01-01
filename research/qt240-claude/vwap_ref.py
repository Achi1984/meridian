"""Referenz: Netto-Rendite eines Round-Trips gegen ein Orderbuch (nur Forschung)."""


def net(asks, bids, fee_bp=10, notional=1000):
    """Netto-Dezimalrendite auf notional oder None bei unzureichender Tiefe.

    asks: Kaufbuch [(Preis, Menge)], aufsteigend. Gekauft wird für notional
    (vor Kosten) über mehrere Stufen. bids: späteres Verkaufsbuch, absteigend;
    dieselbe Menge wird darüber verkauft. Gebühr fee_bp (Basispunkte) je Seite
    auf den jeweiligen Umsatz.
    """
    if notional <= 0:
        return None
    remaining = notional
    qty = 0.0
    for price, size in asks:
        if price <= 0 or size < 0:
            return None
        if remaining <= 0:
            break
        cost = price * size
        if cost >= remaining:
            qty += remaining / price
            remaining = 0
            break
        qty += size
        remaining -= cost
    if remaining > 1e-12 * notional:
        return None

    todo = qty
    proceeds = 0.0
    for price, size in bids:
        if price <= 0 or size < 0:
            return None
        if todo <= 0:
            break
        take = min(size, todo)
        proceeds += take * price
        todo -= take
    if todo > 1e-12 * qty:
        return None

    fee = fee_bp / 10000.0
    return (proceeds - notional - fee * notional - fee * proceeds) / notional

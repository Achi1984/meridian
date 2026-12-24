"""Unabhängiger Bid-Walk (M15.03, Refs #2465)."""

def sell(bids, quantity):
    """Gewichteter Durchschnittspreis eines Verkaufs gegen die Bids.

    bids: absteigende Liste (Preis, Basismenge). quantity: positive Zielmenge
    in Basiseinheiten. Gibt None zurück, wenn die Tiefe nicht reicht.
    """
    if quantity <= 0:
        raise ValueError("quantity muss positiv sein")
    remaining = quantity
    notional = 0
    for price, size in bids:
        if size <= 0:
            continue
        take = size if size < remaining else remaining
        notional += price * take
        remaining -= take
        if remaining <= 0:
            return notional / quantity
    return None

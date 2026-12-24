"""Referenz für gestaffelte Rückkäufe (Standardbibliothek)."""

MODES = ("liquid", "equal", "instant")


def _get(seq, idx):
    try:
        return seq[idx]
    except (IndexError, KeyError, TypeError):
        return None


def plan(units, end, partial, prices, volumes, mode):
    """Liefert [(Minute, Menge)] mit höchstens einer Zeile je Minute.

    units: Restmenge zu Beginn; end: letzte Minute (<= 7200), kauft den Rest.
    partial: optionale Minute, reduziert den Rest auf höchstens units/2.
    prices[i]: Preis in Minute i; volumes[i-1]: USDT-Umsatz der Vorminute.
    """
    if mode not in MODES:
        raise ValueError("unbekannter Modus: %r" % (mode,))
    if end > 7200:
        raise ValueError("end darf 7200 nicht überschreiten")
    rest = units
    out = []
    for i in range(1, end + 1):
        buy = 0.0
        if i == end:
            buy = rest
        else:
            if partial is not None and i == partial and rest > units / 2:
                buy += rest - units / 2
                rest -= buy
            if mode == "liquid" and 7195 <= i <= 7199:
                vol = _get(volumes, i - 1)
                price = _get(prices, i)
                if vol and price and vol > 0 and price > 0:
                    extra = min(rest, 0.01 * vol / price)
                    buy += extra
                    rest -= extra
            elif mode == "equal" and 7196 <= i <= 7199:
                extra = rest / (7201 - i)
                buy += extra
                rest -= extra
        if i == end:
            rest = 0.0
        if buy > 0:
            out.append((i, buy))
    return out

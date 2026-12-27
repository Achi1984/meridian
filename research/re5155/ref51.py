"""RE51 unabhängige Referenz: Ausführungskosten und Break-even (synthetisch, stdlib)."""


def _check(entry, exit_):
    if not (entry > 0 and exit_ > 0):
        raise ValueError("entry und exit müssen > 0 sein")


def pnl(cash, entry, exit, bp):
    """Netto-Gewinn eines voll investierten Spotkaufs.

    Gebühr bp (Basispunkte) je Seite, proportional auf das jeweilige Nominal.
    Die Kaufgebühr wird im Kapital reserviert: Nominal = cash / (1 + f),
    Kauf-Gebühr = Nominal * f, zusammen genau cash. Verkauf: Erlös * (1 - f).
    """
    _check(entry, exit)
    if cash < 0 or bp < 0:
        raise ValueError("cash und bp müssen >= 0 sein")
    f = bp / 10000.0
    notional = cash / (1.0 + f)
    qty = notional / entry
    proceeds = qty * exit * (1.0 - f)
    return float(proceeds - cash)


def breakeven(entry, exit):
    """Gebühr in bp je Seite, bei der pnl == 0 ist.

    exit/entry * (1-f)/(1+f) = 1  ->  f = (r-1)/(r+1), r = exit/entry.
    Bei exit <= entry (Bruttoverlust) ist der Wert <= 0: es gibt keinen
    positiven Gebührenspielraum.
    """
    _check(entry, exit)
    r = exit / entry
    return float(10000.0 * (r - 1.0) / (r + 1.0))

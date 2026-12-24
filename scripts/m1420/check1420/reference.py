"""Unabhängige Referenz für die Vetoprüfung (M14.16)."""


def veto(oi_change, funding, sell_share):
    """True, wenn mindestens zwei Bedingungen erfüllt sind.

    Bedingungen: oi_change > 0, funding > 0, sell_share > 0.55.
    Fehlt ein Wert (None), lautet das Ergebnis None.
    """
    if oi_change is None or funding is None or sell_share is None:
        return None
    treffer = (oi_change > 0) + (funding > 0) + (sell_share > 0.55)
    return treffer >= 2

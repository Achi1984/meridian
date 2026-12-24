"""Unabhängige Referenz für die Wochenampel (M14.46)."""
import math


def phase(btc_return, positive, total):
    """Ampelphase: 'green', 'red' oder 'neutral'.

    green: btc_return > 0 und mindestens die Hälfte der Coins positiv.
    red: btc_return <= 0 und weniger als die Hälfte positiv.
    Ungültige Eingaben (keine Coins, positive außerhalb 0..total,
    nicht endliche Rendite, Nicht-Ganzzahlen) lösen ValueError aus.
    """
    for name, v in (("positive", positive), ("total", total)):
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"{name} muss eine ganze Zahl sein")
    if isinstance(btc_return, bool) or not isinstance(btc_return, (int, float)):
        raise ValueError("btc_return muss eine Zahl sein")
    if not math.isfinite(btc_return):
        raise ValueError("btc_return muss endlich sein")
    if total <= 0:
        raise ValueError("total muss > 0 sein")
    if positive < 0 or positive > total:
        raise ValueError("positive muss zwischen 0 und total liegen")
    breadth_ok = 2 * positive >= total
    if btc_return > 0 and breadth_ok:
        return "green"
    if btc_return <= 0 and not breadth_ok:
        return "red"
    return "neutral"

"""TTF141 Referenz: Wochenquote nach zwei Verlustwochen (#3847).

Eingabe: abgeschlossene Sonntagsschluss-Vermögenswerte als (Datum, Wert),
älteste zuerst, lückenlos im Abstand von sieben Tagen. Faktor 0.5, wenn die
letzten zwei Wochenveränderungen beide strikt negativ sind, sonst 1.
Gleichstand zählt nicht als Verlust. Zu kurze Historie (< 3 Werte) ergibt 1.
Ungültige Daten lösen ValueError aus. Es werden nur übergebene Werte gelesen.
"""
import math
from datetime import date, datetime, timedelta

SUNDAY = 6


def _validate(series):
    prev = None
    out = []
    for item in series:
        try:
            d, v = item
        except (TypeError, ValueError):
            raise ValueError("Eintrag muss (Datum, Wert) sein")
        if isinstance(d, datetime) or not isinstance(d, date):
            raise ValueError("Datum ungültig")
        if d.weekday() != SUNDAY:
            raise ValueError("Datum ist kein Sonntag")
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError("Wert ungültig")
        if not math.isfinite(v) or v <= 0:
            raise ValueError("Wert muss endlich und positiv sein")
        if prev is not None and d - prev != timedelta(days=7):
            raise ValueError("Wochen nicht lückenlos oder nicht aufsteigend")
        prev = d
        out.append(v)
    return out


def quota_factor(series):
    """Faktor für die Woche nach dem letzten übergebenen Sonntagsschluss."""
    values = _validate(series)
    if len(values) < 3:
        return 1.0
    a, b, c = values[-3:]
    return 0.5 if b < a and c < b else 1.0


def factor_history(series):
    """Faktor je Position, jeweils nur aus der Historie bis dorthin berechnet."""
    items = list(series)
    return [quota_factor(items[: i + 1]) for i in range(len(items))]

"""Referenz fuer die Kalenderpruefung D30 (M15.06, Refs #2468)."""
from datetime import date, timedelta


def calendar(bn_start, ok_start):
    """Liefert (Datum frueheste Start + 30, OKX-Alter am Binance-Tag 30, Status).

    Eingaben: ISO-UTC-Daten 'YYYY-MM-DD'. Das Alter zaehlt ganze Kalendertage
    zwischen OKX-Start und Binance-Start + 30 (kann negativ sein).
    """
    bn = date.fromisoformat(bn_start)
    ok = date.fromisoformat(ok_start)
    d30 = (min(bn, ok) + timedelta(days=30)).isoformat()
    age = (bn + timedelta(days=30) - ok).days
    status = "prior" if age > 0 else "same_day" if age == 0 else "later"
    return d30, age, status

"""Unabhängige Referenz der Ausstiegsregel (Long, 15-Minuten-Bars)."""


def exit_now(age, entry, last, hour_ago, peak, trailing):
    """True, wenn die Long-Position jetzt geschlossen werden soll.

    age: ganzzahlige Anzahl 15-Minuten-Bars seit Einstieg, 16 bis 64 inklusive.
    Sonst ValueError.
    """
    if isinstance(age, bool) or not isinstance(age, int):
        raise ValueError("age muss eine ganze Zahl sein")
    if not 16 <= age <= 64:
        raise ValueError("age muss zwischen 16 und 64 liegen")
    if age == 64:
        return True
    if age in (16, 32) and (last <= entry or last <= hour_ago):
        return True
    if trailing and age >= 32 and last <= peak * 0.98:
        return True
    return False

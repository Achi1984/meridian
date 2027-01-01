"""QT293 Gegenprobe Gewinnrücklauf (#3562). Isolierte Forschung, nur Standardbibliothek."""
import math


def exit_index(returns):
    """Ausstiegsindex für hypothetische Nettoerträge in 5-Minuten-Schritten.

    returns[0] ist der Start, returns[-1] der letzte mögliche Ausstieg.
    Ab Index 1 wird das laufende Maximum (inklusive aktuellem Wert) geführt.
    Fällt der Wert erstmals auf höchstens die Hälfte eines positiven Maximums,
    erfolgt der Ausstieg eine Stufe später (höchstens letzter Index).
    Sonst: letzter Index.
    """
    values = list(returns)
    if not values:
        raise ValueError("returns darf nicht leer sein")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("returns muss endliche Zahlen enthalten")
    last = len(values) - 1
    running_max = None
    for i in range(1, len(values)):
        running_max = values[i] if running_max is None else max(running_max, values[i])
        if running_max > 0 and values[i] <= running_max / 2:
            return min(i + 1, last)
    return last

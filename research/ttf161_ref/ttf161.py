"""TTF161 Referenz: BTC-Tempo-Warnung (nur Standardbibliothek, keine Daten).

Eingabe: abgeschlossene Tagesschlusskurse, älteste zuerst; das letzte Element
ist der letzte abgeschlossene Tag. Die letzte Siebentagesrendite ist
close[-1]/close[-8]-1, die vorige disjunkte close[-8]/close[-15]-1.
Warnung genau dann, wenn 0 < letzte < vorige (strikt; Gleichstand warnt nicht).
"""
import math

WINDOW = 7
MIN_CLOSES = 2 * WINDOW + 1


def _validate(closes):
    if isinstance(closes, (str, bytes)):
        raise ValueError("closes muss eine Folge von Zahlen sein")
    values = []
    for c in closes:
        if isinstance(c, bool) or not isinstance(c, (int, float)):
            raise ValueError("ungültiger Kurs: %r" % (c,))
        if not math.isfinite(c) or c <= 0:
            raise ValueError("ungültiger Kurs: %r" % (c,))
        values.append(float(c))
    return values


def tempo_returns(closes):
    """Gibt (letzte, vorige) Siebentagerendite zurück oder None bei zu kurzer Historie."""
    v = _validate(closes)
    if len(v) < MIN_CLOSES:
        return None
    last = v[-1] / v[-1 - WINDOW] - 1.0
    prev = v[-1 - WINDOW] / v[-1 - 2 * WINDOW] - 1.0
    return last, prev


def tempo_warning(closes):
    """True, wenn 0 < letzte Rendite < vorige Rendite; sonst False (auch bei zu kurzer Historie)."""
    r = tempo_returns(closes)
    if r is None:
        return False
    last, prev = r
    return 0.0 < last < prev

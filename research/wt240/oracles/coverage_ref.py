"""Referenz: deckt die Vereinigung halboffener Intervalle [start, end) vollständig ab?"""


def complete(start, end, spans):
    """True, wenn die Vereinigung der Intervalle [a, b) das Intervall [start, end) lückenlos abdeckt.

    Alle Werte sind ganzzahlige UTC-Millisekunden, start < end, spans unsortiert, a < b.
    Überlappende und aneinander grenzende Intervalle gelten als zusammenhängend.
    """
    cursor = start
    for a, b in sorted(spans):
        if a > cursor:
            return False
        if b > cursor:
            cursor = b
        if cursor >= end:
            return True
    return cursor >= end


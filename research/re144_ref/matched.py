"""RE144: Kontrolle der Vergleichsquote (synthetisch, nur stdlib)."""

FLOOR = 0.25


def matched(q, filtered):
    """Liefert je Monat t max(0.25, q[t] - m_t).

    m_t ist der Mittelwert von (q - filtered) ausschließlich über die Monate
    vor t; für t = 0 gibt es keine Vorgänger, der Abschlag ist 0.
    Voraussetzung: gleich lange Listen, 0.25 <= filtered[i] <= q[i] <= 1.
    """
    if len(q) != len(filtered):
        raise ValueError("q und filtered müssen gleich lang sein")
    for a, b in zip(q, filtered):
        if not (FLOOR <= b <= a <= 1):
            raise ValueError("Quoten müssen 0.25 <= filtered <= q <= 1 erfüllen")
    result = []
    total = 0.0
    for t, (a, b) in enumerate(zip(q, filtered)):
        discount = total / t if t else 0.0
        result.append(max(FLOOR, a - discount))
        total += a - b
    return result

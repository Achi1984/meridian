"""Zeitgewichteter Index mit externen Einzahlungen (synthetisch, nur stdlib)."""

START_CAPITAL = 1000.0
START_INDEX = 1000.0


def index(values, deposits):
    """Zeitgewichtete Indexstände je Tag.

    values:   positive Kontoschlussstände je Tag
    deposits: externe, nichtnegative Einzahlungen zu Tagesbeginn
    Tagesfaktor = Schluss / (Vortagsschluss + Einzahlung); Vortag des ersten
    Tages ist das Startkapital 1000. Der Index startet bei 1000; die Liste
    enthält je Tag einen Stand (ohne den Startwert).
    """
    values = list(values)
    deposits = list(deposits)
    if len(values) != len(deposits):
        raise ValueError("values und deposits müssen gleich lang sein")
    level = START_INDEX
    prev = START_CAPITAL
    out = []
    for close, dep in zip(values, deposits):
        if close <= 0:
            raise ValueError("Schlussstände müssen positiv sein")
        if dep < 0:
            raise ValueError("Einzahlungen dürfen nicht negativ sein")
        level *= close / (prev + dep)
        out.append(level)
        prev = close
    return out

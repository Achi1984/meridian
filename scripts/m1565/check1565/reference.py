"""Unabhängige Referenz der Auswahlregel M15.61–62 (rein synthetisch)."""

AGES = (7, 30)
PHASES = ("up", "down", "flat")


def select(age, keep, phase):
    """Gibt (ausgewählt, age == 30) zurück.

    ausgewählt: age == 30 oder (age == 7 und keep und phase == "flat").
    Ungültige Eingaben lösen ValueError aus.
    """
    if type(age) is not int or age not in AGES:
        raise ValueError(f"age muss 7 oder 30 sein: {age!r}")
    if type(keep) is not bool:
        raise ValueError(f"keep muss bool sein: {keep!r}")
    if type(phase) is not str or phase not in PHASES:
        raise ValueError(f"phase muss up, down oder flat sein: {phase!r}")
    is30 = age == 30
    return (is30 or (age == 7 and keep and phase == "flat"), is30)

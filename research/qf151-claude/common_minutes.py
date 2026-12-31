"""Gemeinsame Abdeckung mehrerer Arme auf einem halboffenen UTC-Minutenraster [begin, end)."""
MIN = 60_000


def common_minutes(arms, begin, end):
    """arms: {name: Iterable[int ms]} beobachtete Minuten. Liefert gemeinsame Abdeckung.

    Eine Minute zählt nur, wenn jeder Arm sie beobachtet hat. Fehlt mindestens ein Arm,
    gehört sie zur Ausfallserie, auch am Rand. Werte außerhalb des Fensters und doppelte
    Werte werden ignoriert; nicht auf die Minute ausgerichtete Werte sind ein Fehler.
    """
    if any(type(x) is not int or x % MIN for x in (begin, end)) or begin >= end:
        raise ValueError('window')
    if not arms:
        raise ValueError('arms')
    sets = {}
    for name, values in arms.items():
        s = set()
        for v in values:
            if type(v) is not int or v % MIN:
                raise ValueError('slot')
            if begin <= v < end:
                s.add(v)
        sets[name] = s
    common = set.intersection(*sets.values())
    longest = streak = 0
    for t in range(begin, end, MIN):
        streak = 0 if t in common else streak + 1
        longest = max(longest, streak)
    expected = (end - begin) // MIN
    return dict(expected=expected, common=len(common), missing=expected - len(common),
                longest_gap=longest, per_arm={n: len(s) for n, s in sets.items()})

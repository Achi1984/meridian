"""M22.61: Verlusttage-Zählung für zwei Renditereihen (nur stdlib)."""
import math


def _check(x):
    if not isinstance(x, (list, tuple)) or not x:
        raise ValueError("Liste muss nichtleer sein")
    for v in x:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("Rendite muss endliche Zahl sein")


def counts(a, b):
    """(Anzahl a<0, Anzahl b<0, beide<0, längste Folge beide<0, Mittel b bei a<0 oder None)."""
    _check(a)
    _check(b)
    if len(a) != len(b):
        raise ValueError("Listen müssen gleich lang sein")
    na = nb = both = longest = run = 0
    sel = []
    for x, y in zip(a, b):
        na += x < 0
        nb += y < 0
        if x < 0:
            sel.append(y)
        if x < 0 and y < 0:
            both += 1
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    return na, nb, both, longest, (math.fsum(sel) / len(sel) if sel else None)

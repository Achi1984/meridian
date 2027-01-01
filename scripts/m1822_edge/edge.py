"""Unabhängige Randfallprüfung der Kategorie aus #2559 (nur Standardbibliothek)."""
from datetime import datetime
from zoneinfo import ZoneInfo


def datum_erlaubt(jetzt=None):
    """False ab 2027 (Europe/Vienna): dann ohne Auswertung stoppen."""
    jetzt = jetzt or datetime.now(ZoneInfo("Europe/Vienna"))
    return jetzt.year < 2027


def _groesste_komponente(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        a, b = e
        if not (0 <= a < n and 0 <= b < n):
            raise ValueError(f"Kante {e!r} außerhalb 0..{n - 1}")
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    groessen = {}
    for i in range(n):
        r = find(i)
        groessen[r] = groessen.get(r, 0) + 1
    return max(groessen.values())


def classify(n, breadth, edges):
    if n < 1:
        raise ValueError("n muss mindestens 1 sein")
    if n == 1:
        return "single"
    if n > 3:
        if breadth is None:
            return "missing"
        if breadth <= 0.20:
            return "wave"
    if edges is None:
        return "missing"
    groesste = _groesste_komponente(n, edges)
    if groesste >= 2 and 2 * groesste >= n:
        return "cluster"
    return "mixed"

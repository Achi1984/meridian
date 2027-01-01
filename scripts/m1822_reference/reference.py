"""M18.22 unabhängige Referenz (nur Standardbibliothek, keine Datenzugriffe).

Festlegungen, soweit der Auftrag sie offen lässt:
- breadth = Anteil steigender Altcoins im historischen Korb (24h bis D-1 00 UTC).
  Marktwelle: n > 3 und breadth <= 0.20.
- cluster = Anteil der N in der größten zusammenhängenden Komponente
  (Pearson >= 0,70). Korrelierte Gruppe: cluster >= 0.5.
- Einzelgewicht: jedes auswertbare Signal zählt gleich (Summe size*mean / Summe size).
  Tagesgewicht: jeder Tag zählt gleich (einfacher Mittelwert der Tagesmittel).
  Tage mit size <= 0 oder mean None entfallen in beiden Gewichtungen und in der Steigung.
"""
import math

WAVE_BREADTH_MAX = 0.20
CLUSTER_MIN = 0.5


def classify(n, breadth, cluster):
    if n is None or n < 1:
        return "missing"
    if n > 3:
        if breadth is None:
            return "missing"
        if breadth <= WAVE_BREADTH_MAX:
            return "wave"
    if n == 1:
        return "single"
    if cluster is None:
        return "missing"
    return "cluster" if cluster >= CLUSTER_MIN else "mixed"


def _valid_days(counts, means, sizes):
    if not (len(counts) == len(means) == len(sizes)):
        raise ValueError("Listen ungleich lang")
    return [(c, m, s) for c, m, s in zip(counts, means, sizes)
            if m is not None and s is not None and s > 0 and c >= 1]


def measures(counts, means, sizes):
    """(OLS-Steigung der Tagesmittel auf log2 N mit Interzept, Tagesgewicht - Einzelgewicht).

    Steigung ist None, wenn weniger als zwei Tage oder alle log2 N gleich sind.
    Bei keinem gültigen Tag: (None, None).
    """
    days = _valid_days(counts, means, sizes)
    if not days:
        return (None, None)
    day_w = sum(m for _, m, _ in days) / len(days)
    single_w = sum(m * s for _, m, s in days) / sum(s for _, _, s in days)
    xs = [math.log2(c) for c, _, _ in days]
    ys = [m for _, m, _ in days]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = None if sxx == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return (slope, day_w - single_w)


def holm(p, m=None):
    """Holm-Bonferroni-angepasste p-Werte in Eingangsreihenfolge; m Standard len(p) (hier 352)."""
    m = len(p) if m is None else m
    if m < len(p):
        raise ValueError("m kleiner als Anzahl p-Werte")
    order = sorted(range(len(p)), key=lambda i: p[i])
    out = [0.0] * len(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        out[i] = running
    return out

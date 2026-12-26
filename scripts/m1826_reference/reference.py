"""M18.26 unabhängige Referenz (nur Standardbibliothek, isolierter Entwurf).

Prüft nur Rechenregeln. Keine Rohdaten gelesen, keine Kausalität behauptet.
"""
from __future__ import annotations

import math
from itertools import permutations


def shapley(early, late):
    """Shapley-Beiträge der vier Faktoren zur Differenz prod(late) - prod(early).

    Mittel über alle 4! Permutationen: Faktoren wechseln der Reihe nach von
    early auf late, der Beitrag ist der Zuwachs des Produkts bei diesem Schritt.
    Die Summe der Beiträge ist exakt die Produktdifferenz (Effizienz).
    """
    if len(early) != 4 or len(late) != 4:
        raise ValueError("genau vier Faktoren je Liste erforderlich")
    e = [float(x) for x in early]
    l = [float(x) for x in late]
    contrib = [0.0] * 4
    perms = list(permutations(range(4)))
    for order in perms:
        cur = e[:]
        before = math.prod(cur)
        for i in order:
            cur[i] = l[i]
            after = math.prod(cur)
            contrib[i] += after - before
            before = after
    return [c / len(perms) for c in contrib]


def holm(p):
    """Holm-Bonferroni-angepasste p-Werte, in der Reihenfolge der Eingabe.

    Schrittweise absteigend, monoton nicht fallend, bei 1 gedeckelt.
    Gleiche p-Werte werden stabil nach Eingabeposition geordnet.
    """
    vals = [float(x) for x in p]
    for x in vals:
        if math.isnan(x) or x < 0.0 or x > 1.0:
            raise ValueError("p-Werte müssen in [0, 1] liegen")
    m = len(vals)
    order = sorted(range(m), key=lambda i: (vals[i], i))
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * vals[i]))
        adj[i] = running
    return adj


def cohort(pnls):
    """Kohorte einer Woche/eines Monats: (Summe, Anzahl, Vorzeichen -1/0/1)."""
    vals = [float(x) for x in pnls]
    if any(not math.isfinite(x) for x in vals):
        raise ValueError("nur endliche Trade-Ergebnisse erlaubt")
    total = math.fsum(vals)
    sign = (total > 0) - (total < 0)
    return (total, len(vals), sign)

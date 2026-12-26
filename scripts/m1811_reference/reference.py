"""Unabhängige Referenz M18.11-20: Phasenzuordnung und Holm-Korrektur.

Reine Rechenlogik, kein Datenzugriff. Alle Vorzeichen werden mit Fraction
exakt bestimmt (keine Gleitkomma-Rundung).
"""
from fractions import Fraction
from math import isnan

PHASES = ("panic", "onset", "decline", "stabilize", "recovery", "other")
HALF = Fraction(1, 2)
PANIC_MAX = Fraction(1, 5)
N_TESTS = 280


def _count(x, name):
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError(f"{name} muss int sein")
    return x


def classify(n0, n1, n2, n, h):
    """Gibt (phase, v, a, long, short, pause) zurück.

    n0, n1, n2: Coins mit positiver Rendite im jüngsten, mittleren und
    ältesten h-Fenster; n: gemeinsamer Nenner (gleiche Coins in allen
    Fenstern); h: Fensterlänge in Stunden.
    B_i = n_i/n; v = (B0-B1)/h; a = (B0-2*B1+B2)/h**2 (beide als Fraction).
    Reihenfolge: panic (B0<=20 % und v<0), onset (B1>=50 % und B0<50 %),
    decline (B0<50 % und v<0), stabilize (B1<50 %, B0<50 %, v>=0),
    recovery (B1<50 % und B0>=50 %), sonst other.
    long: recovery und a>0; short: onset/decline und a<0;
    pause: panic oder stabilize (beide Seiten).
    """
    for val, name in ((n0, "n0"), (n1, "n1"), (n2, "n2"), (n, "n")):
        _count(val, name)
    if n <= 0:
        raise ValueError("n muss positiv sein")
    if not all(0 <= x <= n for x in (n0, n1, n2)):
        raise ValueError("Anzahlen müssen zwischen 0 und n liegen")
    h = Fraction(h)
    if h <= 0:
        raise ValueError("h muss positiv sein")
    b0, b1, b2 = Fraction(n0, n), Fraction(n1, n), Fraction(n2, n)
    v = (b0 - b1) / h
    a = (b0 - 2 * b1 + b2) / (h * h)
    if b0 <= PANIC_MAX and v < 0:
        phase = "panic"
    elif b1 >= HALF and b0 < HALF:
        phase = "onset"
    elif b0 < HALF and v < 0:
        phase = "decline"
    elif b1 < HALF and b0 < HALF and v >= 0:
        phase = "stabilize"
    elif b1 < HALF and b0 >= HALF:
        phase = "recovery"
    else:
        phase = "other"
    long_ = phase == "recovery" and a > 0
    short = phase in ("onset", "decline") and a < 0
    pause = phase in ("panic", "stabilize")
    return (phase, v, a, long_, short, pause)


def holm(p, expected=N_TESTS):
    """Holm-Bonferroni-angepasste p-Werte in Eingabereihenfolge.

    None, NaN oder Werte außerhalb [0,1] (unbrauchbare Tests) zählen als
    p=1, bleiben aber im Nenner m. Es werden genau `expected` Werte
    verlangt (None: keine Längenprüfung).
    """
    p = list(p)
    m = len(p)
    if expected is not None and m != expected:
        raise ValueError(f"{expected} p-Werte erwartet, {m} erhalten")
    clean = []
    for x in p:
        if x is None or isnan(x) or x < 0 or x > 1:
            x = 1.0
        clean.append(float(x))
    order = sorted(range(m), key=lambda i: (clean[i], i))
    adj = [1.0] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * clean[i]))
        adj[i] = run
    return adj

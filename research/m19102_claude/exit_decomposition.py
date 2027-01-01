"""M19.102: unabhängige Zerlegung des Paper-Ausstiegs (nur synthetisch, brutto).

Horizont q*(P-R), Bewegung q*(m-P), Spread q*(b-m), Tiefe q*(F-b); Summe q*(F-R).
Keine Gebühren, kein Funding.
"""
from __future__ import annotations

import math
from datetime import datetime
from zoneinfo import ZoneInfo

LIMIT_MS = int(datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Vienna")).timestamp() * 1000)
MAX_QUOTE_AGE_MS = 10_000


def _num(name, v, positive=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{name} muss endlich und numerisch sein")
    if positive and v <= 0:
        raise ValueError(f"{name} muss positiv sein")
    return float(v)


def _ms(name, v):
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"{name} muss ganze Unix-Millisekunden sein")
    if v < 0 or v >= LIMIT_MS:
        raise ValueError(f"{name} außerhalb [0, 2027-01-01 Europe/Vienna)")
    return v


def decompose_exit(q, R, P, F, exit, snapshots, reference_time, exit_time_planned=None):
    """Zerlegt q*(F-R) in Horizont, Bewegung, Spread und Tiefe.

    snapshots: Liste von Dicts mit last, quote, b, a (Zeiten in ms).
    reference_time / exit_time_planned: Benchmarkzeiten (R bzw. P), nur Bereichsprüfung.
    Wirft ValueError, wenn Eingaben oder Buch ungültig sind; es wird nie geschätzt.
    """
    q = _num("q", q, True)
    R, P, F = _num("R", R, True), _num("P", P, True), _num("F", F, True)
    exit = _ms("exit", exit)
    _ms("reference_time", reference_time)
    if exit_time_planned is not None:
        _ms("exit_time_planned", exit_time_planned)
    matches = []
    for s in snapshots or []:
        last = _ms("last", s["last"])
        if last == exit:
            matches.append(s)
    if not matches:
        raise ValueError("kein Snapshot mit last == exit")
    if len(matches) > 1:
        raise ValueError("mehrdeutig: mehrere Snapshots mit last == exit")
    s = matches[0]
    quote = _ms("quote", s["quote"])
    age = s["last"] - quote
    if not 0 <= age <= MAX_QUOTE_AGE_MS:
        raise ValueError("Orderbuch veraltet oder aus der Zukunft")
    b = _num("b", s["b"], True)
    a = _num("a", s["a"], True)
    if not b < a:
        raise ValueError("ungültiges Buch: b < a verletzt")
    m = (b + a) / 2
    parts = {
        "horizont": q * (P - R),
        "bewegung": q * (m - P),
        "spread": q * (b - m),
        "tiefe": q * (F - b),
    }
    parts["summe"] = q * (F - R)
    return parts

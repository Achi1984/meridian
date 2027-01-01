"""QF75-79 synthetische Referenz: Frische, Vollstaendigkeit, belegbare Verlustschwelle.

Keine externen Daten, keine Orders. Zeiten in ms seit Epoche (UTC).
"""
MINUTE = 60_000
WEEK_MINUTES = 10_080
MAX_AGE_MS = 300_000  # bestehende TS-Grenze, inklusive
ARMS = ("ALGO120", "ALGO240", "WLD")


def minute_of(ts_ms):
    """UTC-Minute (Beginn) eines Zeitpunkts."""
    return ts_ms - ts_ms % MINUTE


def freshness(observed_ms, source_ms):
    """'ok' bei 0 <= Alter <= 300000 ms, 'stale' darueber, 'future' bei negativem Alter."""
    age = observed_ms - source_ms
    if age < 0:
        return "future"
    return "ok" if age <= MAX_AGE_MS else "stale"


def completeness(week_start_ms, records):
    """records: {Kette: [(minute_ms, ok)]}; jede Kette getrennt, keine Ersetzung.

    Zaehlt Minuten der UTC-Woche [start, start+10080 min). Ausserhalb liegende,
    doppelte oder nicht-ok Eintraege zaehlen nicht. Gepaart = in allen Ketten ok.
    """
    if week_start_ms % MINUTE:
        raise ValueError("Wochenstart nicht auf Minute")
    end = week_start_ms + WEEK_MINUTES * MINUTE
    good = {}
    for chain, rows in records.items():
        s = set()
        for m, ok in rows:
            if ok and m % MINUTE == 0 and week_start_ms <= m < end:
                s.add(m)
        good[chain] = s
    paired = set.intersection(*good.values()) if good else set()
    return {
        "perChain": {c: len(s) for c, s in good.items()},
        "paired": len(paired),
        "missingPaired": WEEK_MINUTES - len(paired),
        "complete": len(paired) == WEEK_MINUTES,
    }


def loss_evidence(equity0, positions, fees, threshold, observed_ms):
    """Verlust nur belegbar, wenn jede offene Position eine frische Marke hat.

    positions: [{qty (vorzeichenbehaftet), entry, mark, markTs}], fees >= 0 bereits
    im Ledger. Bruttonominal sagt nichts ueber Margin und geht nicht ein.
    Rueckgabe: ('proven'|'not_proven'|'unknown', Verlust). Positionen mit
    veralteter/zukuenftiger Marke werden nicht glattgestellt: Ergebnis 'unknown'.
    """
    pnl = 0.0
    for p in positions:
        if freshness(observed_ms, p["markTs"]) != "ok":
            return "unknown", None
        pnl += p["qty"] * (p["mark"] - p["entry"])
    loss = -(pnl - fees)
    return ("proven" if loss >= threshold else "not_proven"), loss

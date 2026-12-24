"""OKX-Referenz für Tag 7 und Short-Stopp (M13.60, Refs #2378)."""
from datetime import datetime, timedelta, timezone

MINUTES = 7200
STOP_FACTOR = 1.10
REL_TOL = 1e-13


def entry(iso):
    """UTC-Kalendertag +7 Tage ab ISO-Zeit mit Zeitzone, als ISO-Datum."""
    t = datetime.fromisoformat(iso.strip().replace("Z", "+00:00").replace("z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("ISO-Zeit ohne Zeitzone")
    day = t.astimezone(timezone.utc).date()
    return (day + timedelta(days=7)).isoformat()


def exit_short(bars, final):
    """Ausstieg eines Shorts. bars: 7200 Minuten [open, high], final: Folgeopen.

    Einstiegspreis ist der Open der ersten Minute. Erstes Hoch >= 110 % des
    Einstiegs (relative Toleranz 1e-13) ergibt (Minute, max(Schwelle, Open,
    Folgeopen), 'stop'), sonst (7200, final, 'time').
    """
    if len(bars) != MINUTES:
        raise ValueError(f"{MINUTES} Minuten erwartet, erhalten {len(bars)}")
    for o, h in bars:
        if not (o > 0 and h > 0):
            raise ValueError("Preise müssen positiv sein")
    if not final > 0:
        raise ValueError("final muss positiv sein")
    threshold = bars[0][0] * STOP_FACTOR
    for i, (o, h) in enumerate(bars):
        if h >= threshold * (1 - REL_TOL):
            nxt = bars[i + 1][0] if i + 1 < MINUTES else final
            return (i + 1, max(threshold, o, nxt), "stop")
    return (MINUTES, final, "time")

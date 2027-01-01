"""Referenz: Planverkauf bei konkurrierenden Signalzeiten (M19.106).

Rein synthetisch, keine externen Daten, keine Betriebsänderung.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

MINUTE_MS = 60_000
QUARTER_MS = 15 * MINUTE_MS
HOLD_MINUTES = (240, 300, 360, 420, 480)
MAX_MINUTE = 6
# Sperre: 2027-01-01 00:00 Wien, ab hier (inklusive) ist jede Zeit gesperrt.
LOCK_MS = int(datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Vienna"))
              .astimezone(timezone.utc).timestamp() * 1000)


def planned_exit(t, hold_minutes, signal_times, volumes):
    """Gibt (konflikt, minute) zurück.

    t: Signal in UTC-Unix-ms (Viertelstundenraster); Termin T = t + h.
    signal_times: eindeutige Signalzeiten in ms, enthält t.
    volumes: Volumen der Minuten 0..6 nach T.
    Planminute 1, bei Konflikt (T in signal_times) Minute 5. Bei Nullvolumen
    erste spätere Minute <= 6 mit Volumen > 0, sonst None (unbekannt).
    """
    if hold_minutes not in HOLD_MINUTES:
        raise ValueError("Haltedauer nicht erlaubt")
    if isinstance(t, bool) or not isinstance(t, int) or t % QUARTER_MS:
        raise ValueError("t muss ganzzahliges Viertelstundenraster in ms sein")
    signals = list(signal_times)
    if len(set(signals)) != len(signals) or t not in signals:
        raise ValueError("Signalzeiten müssen eindeutig sein und t enthalten")
    if any(isinstance(s, bool) or not isinstance(s, int) for s in signals):
        raise ValueError("Signalzeiten müssen ganze Millisekunden sein")
    vols = list(volumes)
    if len(vols) != MAX_MINUTE + 1 or any(v < 0 for v in vols):
        raise ValueError("Volumen: genau 7 Werte >= 0 erwartet")
    termin = t + hold_minutes * MINUTE_MS
    # Sperre: Signal, Signalliste, Termin und gesamtes Fenster (bis Minute 6)
    if max(signals + [termin + MAX_MINUTE * MINUTE_MS]) >= LOCK_MS:
        raise ValueError("Zeit ab 2027-01-01 00:00 Wien gesperrt")
    conflict = termin in signals
    plan = 5 if conflict else 1
    for minute in range(plan, MAX_MINUTE + 1):
        if vols[minute] > 0:
            return conflict, minute
    return conflict, None

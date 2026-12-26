"""Unabhängige Gebühren- und Funding-Referenz (M19.06, Refs #2606).

Reine Standardbibliothek, keine Datenzugriffe. Nur Offline-Forschung.
"""
import math


def _num(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: Zahl erwartet")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name}: nicht endlich")
    return value


def _ts(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: Zeitstempel erwartet")
    if not math.isfinite(value) or value != int(value):
        raise ValueError(f"{name}: ungültiger Zeitstempel")
    return int(value)


def settle(side, qty, entry_ms, exit_ms, entry_px, exit_px, events, bps):
    """Liefert (gross, fees, funding_received, net) in USDT.

    side: 1 Long, -1 Short. bps: Gebühr je Seite in Basispunkten.
    events: Liste (timestamp_ms, mark_price, rate). Funding zählt für
    entry_ms < timestamp <= exit_ms; positive Rate belastet Long.
    """
    if isinstance(side, bool) or side not in (1, -1):
        raise ValueError("side muss 1 oder -1 sein")
    qty = _num("qty", qty)
    entry_px = _num("entry_px", entry_px)
    exit_px = _num("exit_px", exit_px)
    bps = _num("bps", bps)
    if qty <= 0 or entry_px <= 0 or exit_px <= 0:
        raise ValueError("Menge und Preise müssen positiv sein")
    if bps < 0:
        raise ValueError("bps darf nicht negativ sein")
    entry_ms = _ts("entry_ms", entry_ms)
    exit_ms = _ts("exit_ms", exit_ms)
    if exit_ms <= entry_ms:
        raise ValueError("Austritt muss nach Eintritt liegen")

    seen = set()
    funding = 0.0
    for ev in events:
        if not isinstance(ev, (tuple, list)) or len(ev) != 3:
            raise ValueError("Event muss (timestamp_ms, mark_price, rate) sein")
        ts = _ts("event.timestamp_ms", ev[0])
        mark = _num("event.mark_price", ev[1])
        rate = _num("event.rate", ev[2])
        if mark <= 0:
            raise ValueError("Markpreis muss positiv sein")
        if ts in seen:
            raise ValueError(f"doppeltes Event: {ts}")
        seen.add(ts)
        if entry_ms < ts <= exit_ms:
            funding -= side * qty * mark * rate

    gross = side * qty * (exit_px - entry_px)
    fees = bps / 10000.0 * (qty * entry_px + qty * exit_px)
    return (gross, fees, funding, gross - fees + funding)

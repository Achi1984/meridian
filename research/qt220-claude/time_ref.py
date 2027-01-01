"""QT217 unabhängiger Zeittest (#3533): isolierte Referenz, nur Standardbibliothek.

rows: nichtleere Liste von (exit_ms, net). exit_ms = UTC-Unix-Millisekunden,
net = endlicher float (netto je Trade).
"""
import math

DAY_MS = 86_400_000


def audit(rows):
    """Gibt (Tage, positive Tage, Summe ohne besten Tag, Summe ab Index len//2) zurück."""
    rows = list(rows)
    if not rows:
        raise ValueError("rows darf nicht leer sein")
    clean = []
    for exit_ms, net in rows:
        if isinstance(exit_ms, bool) or not isinstance(exit_ms, int):
            raise ValueError("exit_ms muss int sein")
        if isinstance(net, bool) or not isinstance(net, (int, float)) or not math.isfinite(net):
            raise ValueError("net muss endlich sein")
        clean.append((exit_ms, float(net)))
    days = {}
    for exit_ms, net in clean:
        day = exit_ms // DAY_MS  # Floor: korrekt auch vor 1970
        days.setdefault(day, []).append(net)
    day_sums = [math.fsum(v) for v in days.values()]
    positive = sum(1 for s in day_sums if s > 0)
    without_best = math.fsum(day_sums) - max(day_sums)
    ordered = sorted(clean, key=lambda r: r[0])  # stabil
    tail = math.fsum(n for _, n in ordered[len(ordered) // 2:])
    return len(days), positive, without_best, tail

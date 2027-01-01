"""Guide760 · Tagesgrenze (#3883): Referenzfunktion, keine Orders."""
from collections import defaultdict

LIMIT = -5.0
DAY = 86400


def blocked(closed, now):
    """True, wenn am UTC-Tag von `now` die kumulierte Summe abgeschlossener
    Nettoergebnisse (USDT) mindestens einmal <= -5 war.

    closed: Liste (end_seconds, net_usdt). now: UTC-Unix-Sekunden.
    Nur Ausgänge mit Tagesbeginn <= end <= now zählen, die Summe beginnt am
    Tagesbeginn bei 0. Gleiche end-Zeiten werden vor der Prüfung gruppiert.
    Die Sperre gilt bis zum Tageswechsel (danach zählt der neue Tag).
    """
    start = (int(now // DAY)) * DAY
    groups = defaultdict(float)
    for end, net in closed:
        if start <= end <= now:
            groups[end] += net
    total = 0.0
    for end in sorted(groups):
        total += groups[end]
        if total <= LIMIT + 1e-9:
            return True
    return False

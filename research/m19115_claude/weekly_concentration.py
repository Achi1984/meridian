"""M19.115: unabhängige Prüfung der Wochenkonzentration (nur synthetisch)."""
import math
from collections import defaultdict
from datetime import datetime, timezone

# 2027-01-01 00:00 Europe/Vienna (UTC+1) = 2026-12-31 23:00 UTC
CUTOFF_MS = 1798758000000


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name}: keine Zahl")
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError(f"{name}: nicht endlich")
    return x


def _week(ms):
    ms = _num(ms, "exit_ms")
    if isinstance(ms, float):
        if ms != int(ms):
            raise ValueError("exit_ms: nicht ganzzahlig")
        ms = int(ms)
    if ms < 0:
        raise ValueError("exit_ms: negativ")
    if ms >= CUTOFF_MS:
        raise ValueError("exit_ms: ab 2027-01-01 00:00 Wien")
    d = datetime.fromtimestamp(ms // 1000, tz=timezone.utc).isocalendar()
    return (d[0], d[1])


def summarize(trades, excluded):
    weeks = defaultdict(list)
    for t in trades:
        ms, net = t
        key = _week(ms)
        weeks[key].append(_num(net, "net"))
    sums = {k: math.fsum(v) for k, v in weeks.items()}
    ex = set()
    for e in excluded:
        y, w = e
        if isinstance(y, bool) or isinstance(w, bool) or not isinstance(y, int) or not isinstance(w, int):
            raise ValueError("excluded: ungültige Woche")
        ex.add((y, w))
    total = math.fsum(sums.values())
    top = sorted(sums, key=lambda k: (-sums[k], k))[:5]
    own = None if len(sums) <= 5 else math.fsum(v for k, v in sums.items() if k not in top)
    common = math.fsum(v for k, v in sums.items() if k not in ex)
    return {"total": total, "own": own, "common": common, "top": top}

"""Unabhängige Referenz zur Phasenzuordnung (SA59, #3458).

Phase an Tag t hängt nur von Schlusskursen bis t-1 ab.
Trend: Rendite über 63 Handelstage (close[t-1]/close[t-64]-1) > 0 -> "auf", sonst "ab".
Volatilität: Stichproben-Standardabweichung der 20 täglichen einfachen Renditen
bis t-1, verglichen mit dem Median aller früheren gültigen 20er-Volatilitäten
(Fenster endet höchstens bei t-2, die aktuelle zählt nicht mit):
über Median -> "hoch", sonst ("<=") "niedrig".
Die ersten 64 Zeilen (Index 0..63) sind "unbekannt".
"""
import math
import statistics

TREND_TAGE = 63
VOL_TAGE = 20
WARMUP = TREND_TAGE + 1  # 64
UNBEKANNT = None


def _pruefe(closes):
    werte = list(closes)
    for i, c in enumerate(werte):
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c) or c <= 0:
            raise ValueError(f"Schlusskurs {i} ist nicht positiv und endlich: {c!r}")
    return werte


def phasen(closes):
    """Liefert je Tag (trend, vol) mit trend in {"auf","ab"}, vol in {"hoch","niedrig"}
    oder None, solange die Phase unbekannt ist."""
    c = _pruefe(closes)
    n = len(c)
    ret = [None] + [c[i] / c[i - 1] - 1.0 for i in range(1, n)]
    # vol[s]: Volatilität des 20er-Fensters, das bei s endet (s >= 20)
    vol = [None] * n
    for s in range(VOL_TAGE, n):
        vol[s] = statistics.stdev(ret[s - VOL_TAGE + 1 : s + 1])
    out = []
    for t in range(n):
        if t < WARMUP:
            out.append(UNBEKANNT)
            continue
        trend = "auf" if c[t - 1] / c[t - 1 - TREND_TAGE] - 1.0 > 0 else "ab"
        frueher = [v for v in vol[: t - 1] if v is not None]  # Fenster-Ende <= t-2
        med = statistics.median(frueher)
        out.append((trend, "hoch" if vol[t - 1] > med else "niedrig"))
    return out

"""Referenz für M19.68 (ersetzt #2636). Nur Standardbibliothek, reine Offline-Berechnung.

independent(b) erwartet mindestens 481 Minutenbalken (Dicts mit open, high, low,
close, volume) und liefert die Exit-Offsets (Minuten) für 'extend', 'combo', 'trail'.
Schluss der Minute k ist b[k-1]['close']; Exit in Minute k erfolgt zum open von b[k].
"""
import math

MIN_BARS = 481


def _sigma(b):
    prev = b[0]["open"]
    total = 0.0
    for i in range(240):
        c = b[i]["close"]
        total += math.log(c / prev) ** 2
        prev = c
    return math.sqrt(total)


def independent(b):
    if len(b) < MIN_BARS:
        raise ValueError("mindestens %d Minutenbalken nötig" % MIN_BARS)
    c240 = b[239]["close"]
    c210 = b[209]["close"]
    # c210 darf unter dem Einstieg liegen; nur der Vergleich c240 > c210 zählt.
    extend = 480 if (c240 > b[0]["open"] and c240 > c210) else 240
    combo_ext = c240 > b[5]["open"] and c240 > c210
    combo = 480 if combo_ext else 240
    trail = 240
    if combo_ext:
        trail = 480
        sigma = _sigma(b)
        peak = c240
        for k in range(241, 480):
            c = b[k - 1]["close"]
            if c > peak:
                peak = c
            if math.log(peak / c) >= sigma:
                trail = k
                break
    return {"extend": extend, "combo": combo, "trail": trail}

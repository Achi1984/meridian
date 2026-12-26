"""M19.68 Referenz: Verzögerung (extend), combo und trail. Reine Offline-Rechnung."""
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


def _extended(b, ref):
    return b[239]["close"] > ref and b[209]["close"] > ref


def _trail(b, sigma):
    peak = b[239]["close"]
    for k in range(241, 480):
        c = b[k - 1]["close"]
        peak = max(peak, c)
        if math.log(peak / c) >= sigma:
            return k
    return 480


def independent(b):
    if len(b) < MIN_BARS:
        raise ValueError("mindestens 481 Minuten nötig")
    open0 = b[0]["open"]
    open5 = b[5]["open"]
    sigma = _sigma(b)
    extend = 480 if _extended(b, open0) else 240
    if _extended(b, open5):
        combo = 480
        trail = _trail(b, sigma)
    else:
        combo = trail = 240
    return {"extend": extend, "combo": combo, "trail": trail}

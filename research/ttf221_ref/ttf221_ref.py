"""TTF221 Referenz: relative Beschleunigung gegen BTC (nur Python stdlib).

Eingabe: je drei positive Wochenpreise (chronologisch, alt -> neu) für Asset und BTC.
Score = (neue Assetrendite - neue BTC-Rendite) - voriger Abstand,
voriger Abstand = vorige Assetrendite - vorige BTC-Rendite (einfache Renditen).
Qualifiziert nur bei Score > 0, neuer Assetrendite > 0 und neuer Assetrendite > neuer BTC-Rendite.
"""
import math
from typing import NamedTuple, Sequence


class Result(NamedTuple):
    score: float
    asset_new: float
    btc_new: float
    prev_gap: float
    qualifies: bool


def _check(name: str, prices: Sequence[float]) -> list:
    p = list(prices)
    if len(p) != 3:
        raise ValueError(f"{name}: genau drei Preise erforderlich")
    for x in p:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0:
            raise ValueError(f"{name}: Preise müssen endlich und positiv sein")
    return [float(x) for x in p]


def evaluate(asset: Sequence[float], btc: Sequence[float]) -> Result:
    a = _check("asset", asset)
    b = _check("btc", btc)
    a_prev, a_new = a[1] / a[0] - 1.0, a[2] / a[1] - 1.0
    b_prev, b_new = b[1] / b[0] - 1.0, b[2] / b[1] - 1.0
    prev_gap = a_prev - b_prev
    score = (a_new - b_new) - prev_gap
    qualifies = score > 0 and a_new > 0 and a_new > b_new
    return Result(score, a_new, b_new, prev_gap, qualifies)

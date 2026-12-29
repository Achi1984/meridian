"""#3119. Synthetic, fully crossed paths. No data adapters or trading hooks."""
from fractions import Fraction
from math import isfinite
from statistics import mean

from exits import CASES, Result, example

# External index closes numbered 1 to 8. Cross each path with EVERY price case.
INDICES = {
    "up": (101, 102, 103, 104, 105, 106, 107, 108),
    "down": (101, 100, 99, 98, 97, 96, 95, 94),
    "flat": (100,) * 8,
    "late_drop": (101, 102, 103, 99, 95, 91, 87, 83),
    "rebound": (101, 100, 99, 102, 105, 108, 111, 114),
    "missing": (None,) * 8,
}


def regime(index, i):
    """At close i only closes i-3 through i-1 have arrived (one-based)."""
    if len(index) != 8 or not 1 <= i <= 8:
        raise ValueError("invalid index or period")
    if i < 4:
        return "unknown"
    window = index[i-4:i-1]
    if any(type(x) not in (int, float) or not isfinite(x) or x <= 0 for x in window):
        return "unknown"
    start, _, end = map(lambda x: Fraction(str(x)), window)
    if 100 * end <= 99 * start:
        return "bear"
    if 100 * end >= 101 * start:
        return "bull"
    return "sideways"


def phase_exit(name, index, stress):
    """Run only the synthetic fixtures in exits.CASES, each from 1,000 cash."""
    if stress not in (1, 2):
        raise ValueError("invalid stress")
    closes, overrides = CASES[name]
    peak = 100
    protected = False
    for i, price in enumerate(closes, 1):
        peak = max(peak, price)
        if regime(index, i) == "bear" and peak >= 110:
            protected = True
        if price * 100 <= peak * (98 if protected else 95):
            break
    # In these fixtures open[i] equals close[i-1] unless explicitly overridden.
    fill = overrides.get(i, closes[i-1])
    rate = Fraction(stress, 400)
    units = 1000 / (100 * (1 + rate))
    costs = units * (100 + fill) * rate
    return Result(i, fill, float(costs), float(units * (fill - 100) - costs))


if __name__ == "__main__":
    for stress in (1, 2):
        print(f"Synthetic only | cost multiplier {stress} | mean net per 1000")
        for mode in ("trailing", "dynamic"):
            print(mode, round(mean(example(n, mode, stress).net for n in CASES), 2))
        for key, path in INDICES.items():
            runs = [phase_exit(n, path, stress) for n in CASES]
            print(key, *(f"{n}={r.net:.2f}" for n, r in zip(CASES, runs)),
                  f"mean={mean(r.net for r in runs):.2f}")
        pairs = [(phase_exit(n, path, stress), example(n, "trailing", stress))
                 for path in INDICES.values() for n in CASES]
        print("Equal-weight synthetic mean", round(mean(a.net for a, _ in pairs), 2),
              "changed exits", sum(a.signal != b.signal for a, b in pairs),
              "better", sum(round(a.net, 2) > round(b.net, 2) for a, b in pairs),
              "worse", sum(round(a.net, 2) < round(b.net, 2) for a, b in pairs))

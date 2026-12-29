"""Offline mechanical examples for #3116. No input adapters or trading hooks."""
from dataclasses import dataclass
from math import isfinite
from fractions import Fraction

MODES = ("fixed", "trailing", "dynamic")
# Eight closes followed by the exit horizon's opening auction.
# The opening normally equals the previous close. Overrides are zero-based.
CASES = {
    "trend": ([102, 105, 108, 111, 115, 116, 117, 120], {}),
    "reversal": ([104, 112, 115, 112, 110, 108, 106, 103], {}),
    "recovery": ([103, 111, 115, 112, 114, 117, 120, 122], {}),
    "gap": ([105, 111, 114, 110, 92, 91, 94, 95], {4: 90}),
    "weak": ([98, 96, 95, 92, 91, 90, 88, 85], {3: 93}),
    "range": ([103, 101, 105, 102, 99, 101, 102, 100], {}),
}


@dataclass(frozen=True)
class Result:
    signal: int  # number of completed periods
    fill: float
    costs: float
    net: float


def simulate(opens, closes, mode, stress=1):
    """Spot long, one order per side, 1,000 cash units per independent case."""
    if mode not in MODES or stress not in (1, 2):
        raise ValueError("invalid mode or stress")
    if len(closes) != 8 or len(opens) != 9:
        raise ValueError("eight complete periods and a final open required")
    if not all(isfinite(x) and x > 0 for x in (*opens, *closes)):
        raise ValueError("invalid price")
    rate = 0.0025 * stress
    units = 1000 / (opens[0] * (1 + rate))
    entry = Fraction(str(opens[0]))
    peak = entry
    for i, close in enumerate(closes, start=1):
        exact_close = Fraction(str(close))
        peak = max(peak, exact_close)
        protected = mode == "dynamic" and peak * 100 >= entry * 110
        # Compare as integer percentages to avoid rounding a stop price.
        keep = 98 if protected else 95
        if mode != "fixed" and exact_close * 100 <= peak * keep:
            break
    fill = opens[i]
    costs = units * (opens[0] + fill) * rate
    net = units * (fill - opens[0]) - costs
    if not all(isfinite(x) for x in (units, costs, net)) or units <= 0:
        raise ValueError("unsupported numeric range")
    return Result(i, fill, costs, net)


def example(name, mode, stress):
    closes, overrides = CASES[name]
    opens = [100, *closes]
    for index, price in overrides.items():
        opens[index] = price
    return simulate(opens, closes, mode, stress)


if __name__ == "__main__":
    for stress in (1, 2):
        print(f"Synthetic only | cost multiplier {stress} | net per 1000")
        for mode in MODES:
            results = [example(name, mode, stress) for name in CASES]
            print(mode, *(f"{name}={r.net:.2f}" for name, r in zip(CASES, results)),
                  f"mean={sum(r.net for r in results)/len(results):.2f}")

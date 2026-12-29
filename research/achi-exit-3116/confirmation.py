"""Issue #3158. A single additional rule, only the frozen synthetic paths."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import isclose
from statistics import mean

from exits import CASES, example
from phase import INDICES, phase_exit, regime


@dataclass(frozen=True)
class Confirmation:
    peak: int = 100
    tightened: bool = False
    pending: bool = False

    def close(self, price, bear):
        peak = max(self.peak, price)
        tightened = self.tightened or (peak >= 110 and bear)
        breach = tightened and 100 * price <= 98 * peak
        # The wide stop is never delayed. A recovery clears only the streak.
        exit_now = 100 * price <= 95 * peak or (breach and self.pending)
        return Confirmation(peak, tightened, breach), exit_now


def signal(name, index):
    state = Confirmation()
    for i, price in enumerate(CASES[name][0], 1):
        state, exit_now = state.close(price, regime(index, i) == "bear")
        if exit_now:
            return i
    return 8


def net(name, period, stress):
    if type(stress) is not int or stress not in (1, 2):
        raise ValueError("use the two fixed cost levels")
    closes, overrides = CASES[name]
    fill = overrides.get(period, closes[period-1])
    rate = Fraction(stress, 400)
    return 10 * fill * (1-rate) / (1+rate) - 1000


def matrix(stress):
    if set(CASES) != {"trend", "reversal", "recovery", "gap", "weak", "range"} or set(INDICES) != {
        "up", "down", "flat", "late_drop", "rebound", "missing"
    }:
        raise ValueError("fixture set changed")
    rows = {}
    for name, key in product(CASES, INDICES):
        index = INDICES[key]
        phase = phase_exit(name, index, stress)
        wide = example(name, "trailing", stress)
        controls = {}
        for rule, result in (("phase", phase), ("wide", wide)):
            controls[rule] = net(name, result.signal, stress)
            if not isclose(result.net, float(controls[rule]), abs_tol=1e-10, rel_tol=0):
                raise ValueError(f"{name}/{key}/{rule}: inconsistent control")
        rows[name, key] = dict(confirmed=net(name, signal(name, index), stress), **controls)
    return rows


def compare(rows, rule):
    if set(rows) != set(product(CASES, INDICES)) or len(rows) != 36:
        raise ValueError("incomplete paired grid")
    diff = {pair: row["confirmed"]-row[rule] for pair, row in rows.items()}
    leave_out = [mean(d for (case, _), d in diff.items() if case != excluded)
                 for excluded in CASES]
    counts = tuple(sum((d > 0) - (d < 0) == sign for d in diff.values()) for sign in (1, 0, -1))
    return counts, mean(diff.values()), min(diff.values()), min(leave_out), max(leave_out)


if __name__ == "__main__":
    for stress in (1, 2):
        rows = matrix(stress)
        print(f"Synthetic only | {25*stress} bp per side | 36 pairs | net per 1000")
        for rule in ("confirmed", "phase", "wide"):
            print(rule, f"{float(mean(row[rule] for row in rows.values())):.6f}")
        for rule in ("phase", "wide"):
            counts, *metrics = compare(rows, rule)
            print("vs", rule, "better/equal/worse", counts, "mean/worst/leave-path-out range",
                  *(f"{float(value):.6f}" for value in metrics))

"""Synthetic reference calculation for rebalancing costs."""

import math


def solve(values, cash, weights, fee, fixed):
    """Return largest post-cost wealth, with fixed fees counted before costs.

    The unused target weight remains cash. Raise ValueError if no nonnegative
    solution exists or the inputs are not finite, nonnegative, and long-only.
    """
    if len(values) != len(weights):
        raise ValueError("values and weights must have equal lengths")
    if not all(math.isfinite(x) and x >= 0 for x in [*values, cash, *weights, fee, fixed]):
        raise ValueError("inputs must be finite and nonnegative")
    if math.fsum(weights) > 1:
        raise ValueError("weights must sum to at most one")

    total = math.fsum([*values, cash])
    fixed_cost = fixed * sum(
        abs(weight * total - value) > 1e-8
        for value, weight in zip(values, weights)
    )

    def balance(wealth):
        turnover = math.fsum(
            abs(weight * wealth - value)
            for value, weight in zip(values, weights)
        )
        return math.fsum([wealth, fixed_cost, fee * turnover, -total])

    if balance(total) == 0:
        return float(total)

    low, high = 0.0, total
    if balance(low) > 0:
        # A rate above 100% can make the convex balance dip below zero.
        candidates = [
            value / weight
            for value, weight in zip(values, weights)
            if weight and 0 < value / weight < total
        ]
        if not candidates:
            raise ValueError("costs exceed available wealth")
        low = min(candidates, key=balance)
        if balance(low) > 0:
            raise ValueError("costs exceed available wealth")

    while True:
        middle = low + (high - low) / 2
        if middle == low or middle == high:
            break
        if balance(middle) > 0:
            high = middle
        else:
            low = middle
    return float(low + (high - low) / 2)

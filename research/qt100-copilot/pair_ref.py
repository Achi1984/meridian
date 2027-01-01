"""Reference metrics for two separately funded return series."""

import math
from collections.abc import Sequence


def metrics(a: Sequence[float], b: Sequence[float]) -> tuple[int, float, float]:
    """Return shared negative weeks, combined ending wealth, and max drawdown."""
    if not a or not b or len(a) != len(b):
        raise ValueError("return series must be nonempty and have equal length")

    returns = []
    for series in (a, b):
        converted = []
        for value in series:
            if isinstance(value, (bool, str, bytes)):
                raise ValueError("returns must be finite numbers greater than -1")
            try:
                value = float(value)
            except (TypeError, ValueError, OverflowError) as error:
                raise ValueError(
                    "returns must be finite numbers greater than -1"
                ) from error
            if not math.isfinite(value) or value <= -1:
                raise ValueError("returns must be finite numbers greater than -1")
            converted.append(value)
        returns.append(converted)

    balance_a = balance_b = 500.0
    peak = 1000.0
    max_drawdown = 0.0
    common_negative_weeks = 0

    for return_a, return_b in zip(*returns):
        if return_a < 0 and return_b < 0:
            common_negative_weeks += 1
        balance_a *= 1 + return_a
        balance_b *= 1 + return_b
        combined_wealth = balance_a + balance_b
        if not math.isfinite(combined_wealth):
            raise ValueError("combined wealth exceeds finite float range")
        peak = max(peak, combined_wealth)
        max_drawdown = max(max_drawdown, (peak - combined_wealth) / peak)

    return common_negative_weeks, balance_a + balance_b, max_drawdown

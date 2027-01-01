import math
import statistics
from numbers import Real


WINDOW = 64
ANNUALIZATION = math.sqrt(252)
TARGET_VOLATILITY = 0.05


def target(closes):
    try:
        closes = list(closes)
    except TypeError as exc:
        raise ValueError("closes must be an iterable of positive finite numbers") from exc

    if len(closes) < WINDOW:
        return None

    recent = []
    for close in closes[-WINDOW:]:
        if isinstance(close, bool) or not isinstance(close, Real):
            raise ValueError("closes must contain only positive finite numbers")
        try:
            close = float(close)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("closes must contain only positive finite numbers") from exc
        if not math.isfinite(close) or close <= 0:
            raise ValueError("closes must contain only positive finite numbers")
        recent.append(close)

    returns = [current / previous - 1 for previous, current in zip(recent, recent[1:])]
    if any(not math.isfinite(value) for value in returns):
        raise ValueError("close prices produce a non-finite return")

    try:
        volatility = statistics.stdev(returns) * ANNUALIZATION
    except OverflowError as exc:
        raise ValueError("close prices produce non-finite volatility") from exc
    if not math.isfinite(volatility):
        raise ValueError("close prices produce non-finite volatility")
    if volatility == 0:
        return 1.0
    return min(1.0, TARGET_VOLATILITY / volatility)

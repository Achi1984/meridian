import math
import statistics


def weights(series):
    """Return normalized inverse sample-volatility weights for three assets."""
    if not isinstance(series, list) or len(series) != 3:
        raise ValueError("series must contain three lists of returns")

    volatilities = []
    for returns in series:
        if not isinstance(returns, list) or len(returns) != 252:
            raise ValueError("each series must contain 252 returns")
        try:
            if not all(math.isfinite(value) for value in returns):
                raise ValueError("returns must be finite")
            volatility = statistics.stdev(returns)
        except (TypeError, OverflowError) as exc:
            raise ValueError("returns must be finite numbers") from exc
        if not math.isfinite(volatility) or volatility <= 0:
            raise ValueError("each series must have positive finite volatility")
        volatilities.append(volatility)

    smallest = min(volatilities)
    inverse = [smallest / volatility for volatility in volatilities]
    total = math.fsum(inverse)
    return [value / total for value in inverse]

import math


def _prices(values, name):
    try:
        values = tuple(values)
        if any(isinstance(value, (bool, str, bytes, bytearray)) for value in values):
            raise ValueError
        prices = tuple(float(value) for value in values)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{name} must contain 101 finite positive prices") from error

    if len(prices) != 101 or any(not math.isfinite(price) or price <= 0 for price in prices):
        raise ValueError(f"{name} must contain 101 finite positive prices")
    return prices


def residual(alt, btc):
    alt = _prices(alt, "alt")
    btc = _prices(btc, "btc")

    alt_returns = [alt[i] / alt[i - 1] - 1 for i in range(1, 97)]
    btc_returns = [btc[i] / btc[i - 1] - 1 for i in range(1, 97)]
    mean_alt = math.fsum(alt_returns) / 96
    mean_btc = math.fsum(btc_returns) / 96
    btc_variance = math.fsum((value - mean_btc) ** 2 for value in btc_returns)
    if btc_variance == 0:
        raise ValueError("btc returns must have nonzero variance")

    covariance = math.fsum(
        (alt_return - mean_alt) * (btc_return - mean_btc)
        for alt_return, btc_return in zip(alt_returns, btc_returns)
    )
    beta = covariance / btc_variance
    alt_move = alt[-1] / alt[-5] - 1
    btc_move = btc[-1] / btc[-5] - 1
    result = alt_move - beta * btc_move
    if not math.isfinite(result):
        raise ValueError("residual must be finite")
    return result

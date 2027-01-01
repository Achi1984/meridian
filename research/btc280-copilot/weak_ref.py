"""Independent, offline reference for the BTC-relative four-bar return."""

from math import fsum, isfinite


def residual(alt, btc):
    """Return the four-bar alt return less its fitted BTC exposure.

    Fit an OLS slope with intercept on the first 96 simple one-bar returns;
    the final four bars are excluded from the fit.
    """
    if len(alt) != 101 or len(btc) != 101:
        raise ValueError("Both price series must contain exactly 101 closes")
    if any(not isfinite(price) or price <= 0 for series in (alt, btc) for price in series):
        raise ValueError("Closes must be finite and positive")

    alt_returns = [alt[i + 1] / alt[i] - 1 for i in range(96)]
    btc_returns = [btc[i + 1] / btc[i] - 1 for i in range(96)]
    if not all(isfinite(value) for value in alt_returns + btc_returns):
        raise ValueError("Returns must be finite")
    alt_mean = fsum(alt_returns) / 96
    btc_mean = fsum(btc_returns) / 96
    variance = fsum((value - btc_mean) ** 2 for value in btc_returns)
    if variance == 0:
        raise ValueError("BTC returns must have nonzero variance")
    beta = fsum((x - btc_mean) * (y - alt_mean)
                for x, y in zip(btc_returns, alt_returns)) / variance
    result = (alt[-1] / alt[-5] - 1) - beta * (btc[-1] / btc[-5] - 1)
    if not isfinite(result):
        raise ValueError("Residual must be finite")
    return result

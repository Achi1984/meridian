"""One complete UTC day of BTC/USDT minute opens plus next midnight."""
from math import isfinite


def evaluate(opens, midnight):
    if midnight % 86400:
        raise ValueError("UTC boundary required in seconds")
    prices = [opens.get(midnight + 60*i) for i in range(1441)]
    if any(p is None or not isfinite(p) or p <= 0 for p in prices):
        raise ValueError("missing or invalid minute")
    long = prices[30] > prices[0]
    exit_multiple = prices[-1] / prices[1410]
    result = {}
    for bp in (11, 33):
        net = 1000 * (exit_multiple - 1 - bp/10000*(1+exit_multiple))
        result[bp] = dict(filtered=net if long else 0., unconditional=net, cash=0.)
    return result

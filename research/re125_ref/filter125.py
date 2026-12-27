QUOTES = (0.25, 0.5, 0.75, 1)
BTC_USD_NOTIONAL = 50


def exposure(breadth, trend):
    if not isinstance(breadth, list) or not isinstance(trend, list):
        raise ValueError("breadth and trend must be lists")
    if len(breadth) != len(trend):
        raise ValueError("breadth and trend must have equal lengths")
    if any(quote not in QUOTES for quote in breadth):
        raise ValueError("breadth entries must be supported quotes")
    if any(flag not in (0, 1) for flag in trend):
        raise ValueError("trend entries must be 0 or 1")

    return [
        BTC_USD_NOTIONAL * quote if flag == 1 else 0
        for quote, flag in zip(breadth, trend)
    ]

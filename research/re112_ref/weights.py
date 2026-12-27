def targets(symbol: str) -> dict[str, float]:
    if not isinstance(symbol, str):
        raise TypeError("symbol must be a string")
    if symbol not in ("ACWI", "USMV", "QUAL"):
        raise ValueError("unsupported symbol")
    return {symbol: 2 / 3, "GLD": 1 / 3}

def pnl(q, entry, exit, side, fee, funding):
    if q <= 0:
        raise ValueError("q must be positive")
    if side not in (-1, 1):
        raise ValueError("side must be -1 or 1")
    gross = q * (exit - entry) * side
    fees = fee * q * (entry + exit)
    return gross - fees - funding

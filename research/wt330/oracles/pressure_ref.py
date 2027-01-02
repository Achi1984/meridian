from decimal import Decimal


def classify(d, v, b, w, c):
    """Classify directed taker pressure across two consecutive bars."""
    if d not in (-1, 1):
        raise ValueError("direction must be -1 or 1")
    v, b, w, c = (Decimal(str(value)) for value in (v, b, w, c))
    if not all(value.is_finite() for value in (v, b, w, c)) or v <= 0 or w <= 0:
        raise ValueError("values must be finite and volumes positive")

    def pressure(volume, buy):
        volume_num, volume_den = volume.as_integer_ratio()
        buy_num, buy_den = buy.as_integer_ratio()
        return d * (2 * buy_num * volume_den - volume_num * buy_den), volume_num * buy_den

    first_num, first_den = pressure(v, b)
    second_num, second_den = pressure(w, c)
    return first_num > 0, second_num * first_den < first_num * second_den, second_num <= 0


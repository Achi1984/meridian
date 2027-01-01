import math


def delayed(side, btc0, btc1, alt0, alt1) -> bool:
    if side not in (-1, 1) or not all(
        math.isfinite(price) and price > 0 for price in (btc0, btc1, alt0, alt1)
    ):
        return False
    return 0 <= side * (alt1 / alt0 - 1) < side * (btc1 / btc0 - 1)

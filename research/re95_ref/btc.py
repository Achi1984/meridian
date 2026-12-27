import math


def trade(value: float, cash: float, target: float, fee: float) -> tuple[float, float, float]:
    """Rebalance BTC value toward an absolute USD target, charging a decimal fee."""
    if not all(math.isfinite(amount) for amount in (value, cash, target, fee)):
        raise ValueError("amounts and fee must be finite")
    if value < 0 or cash < 0 or target < 0 or fee < 0:
        raise ValueError("amounts and fee must be non-negative")

    if target > value:
        desired_purchase = target - value
        purchase = min(desired_purchase, cash / (1 + fee))
        costs = purchase * fee
        return value + purchase, max(0.0, cash - purchase - costs), costs

    sale = value - target
    costs = sale * fee
    return target, cash + sale - costs, costs

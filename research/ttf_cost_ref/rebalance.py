"""Independent proportional-fee model for spot portfolio rebalancing."""

import math
from collections.abc import Mapping
from numbers import Real


def _finite_nonnegative(value, name):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite nonnegative number")
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    return value


def _mapping_values(values, name):
    if not isinstance(values, Mapping):
        raise ValueError(f"{name} must be a mapping")
    result = {}
    for key, value in values.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"{name} keys must be nonempty strings")
        result[key] = _finite_nonnegative(value, f"{name}[{key!r}]")
    return result


def calculate_rebalance(current_positions, cash, target_weights, fee_bps):
    """Return post-fee wealth and trades for target asset weights.

    Target weights apply to post-fee net wealth. Any unallocated target weight
    remains as cash. Fees are charged on gross buys and gross sells separately.
    """
    positions = _mapping_values(current_positions, "current_positions")
    targets = _mapping_values(target_weights, "target_weights")
    cash = _finite_nonnegative(cash, "cash")
    fee_bps = _finite_nonnegative(fee_bps, "fee_bps")
    if fee_bps >= 10_000:
        raise ValueError("fee_bps must be less than 10000")
    if any(weight > 1 for weight in targets.values()):
        raise ValueError("each target weight must be at most 1")

    target_total = math.fsum(targets.values())
    if target_total > 1:
        raise ValueError("target weights must sum to at most 1")

    try:
        initial_wealth = math.fsum((*positions.values(), cash))
    except OverflowError as error:
        raise ValueError("total current wealth must be finite") from error
    if not math.isfinite(initial_wealth):
        raise ValueError("total current wealth must be finite")
    fee_rate = fee_bps / 10_000
    tolerance = 1e-14 * max(1.0, initial_wealth)
    low, high = 0.0, initial_wealth
    for iteration in range(1, 101):
        net_wealth = low + (high - low) / 2
        trade_values = (
            targets.get(asset, 0.0) * net_wealth - positions.get(asset, 0.0)
            for asset in positions.keys() | targets.keys()
        )
        implied_wealth = initial_wealth - fee_rate * math.fsum(
            abs(trade) for trade in trade_values
        )
        if implied_wealth > net_wealth:
            low = net_wealth
        else:
            high = net_wealth
        if high - low <= tolerance:
            net_wealth = low + (high - low) / 2
            break
    else:
        raise ArithmeticError("fee bisection did not converge")

    assets = positions.keys() | targets.keys()
    final_positions = {
        asset: targets.get(asset, 0.0) * net_wealth for asset in sorted(assets)
    }
    buys = {
        asset: max(0.0, final_positions[asset] - positions.get(asset, 0.0))
        for asset in final_positions
    }
    sells = {
        asset: max(0.0, positions.get(asset, 0.0) - final_positions[asset])
        for asset in final_positions
    }
    buy_fees = fee_rate * math.fsum(buys.values())
    sell_fees = fee_rate * math.fsum(sells.values())
    cash_after_sales = cash + math.fsum(sells.values()) - sell_fees
    final_cash = cash_after_sales - math.fsum(buys.values()) - buy_fees
    tolerance = 1e-10 * max(1.0, initial_wealth)
    if final_cash < -tolerance:
        raise ArithmeticError("rebalance would require negative cash")
    if final_cash < 0:
        final_cash = 0.0

    return {
        "initial_wealth": initial_wealth,
        "net_wealth": net_wealth,
        "positions": final_positions,
        "cash": final_cash,
        "cash_after_sales": cash_after_sales,
        "buys": buys,
        "sells": sells,
        "buy_fees": buy_fees,
        "sell_fees": sell_fees,
        "total_fees": buy_fees + sell_fees,
        "iterations": iteration,
    }

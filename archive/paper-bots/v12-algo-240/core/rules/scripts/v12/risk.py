"""Pure V12 paper veto. The caller serializes checks and reservations.

Pass stopped=True whenever STOP is present or its status is unknown. Use
marked net equity, UTC day/week opening equity and all-time high water mark.
Include outstanding reservations and estimated exit costs in risk amounts.
Every exposure belongs to one fixed group. Never share simulated risk budgets
across unrelated comparison accounts. Only a verified reduction is an exit.
"""
from decimal import Decimal
from fractions import Fraction


def _amount(value):
    if type(value) not in (int, float, Decimal):
        raise ValueError
    return Fraction(str(value))


def allow(state: dict, order: dict) -> tuple[bool, str]:
    """Return admission and reason. A veto only blocks new exposure."""
    if not isinstance(order, dict):
        return False, "invalid_order"
    if order.get("action") == "exit":
        return True, "exit"
    if order.get("action") != "entry":
        return False, "invalid_order"
    if not isinstance(state, dict) or state.get("stopped") is not False:
        return False, "stop"
    try:
        equity, day, week, peak, opened = (
            _amount(state[k]) for k in ("equity", "day_start", "week_start", "peak", "open_risk")
        )
        groups = state["group_risk"]
        group, size = order["group"], _amount(order["risk"])
        if not isinstance(groups, dict) or not isinstance(group, str) or not group.strip() or size <= 0:
            return False, "invalid_input"
        if any(not isinstance(k, str) or not k.strip() for k in groups):
            return False, "invalid_group"
        amounts = {k: _amount(v) for k, v in groups.items()}
    except (KeyError, ValueError, ArithmeticError):
        return False, "invalid_input"
    if min(day, week, equity) <= 0 or max(day, week, equity) > peak:
        return False, "invalid_equity"
    if any(v < 0 for v in amounts.values()) or sum(amounts.values()) != opened:
        return False, "inconsistent_risk"
    if equity * 100 <= day * 97:
        return False, "daily_loss"
    if equity * 100 <= week * 94:
        return False, "weekly_loss"
    if equity * 100 <= peak * 90:
        return False, "drawdown"
    if size * 200 > equity:
        return False, "trade_risk"
    if (opened + size) * 200 > equity * 5:
        return False, "portfolio_risk"
    amounts[group] = amounts.get(group, 0) + size
    if max(amounts.values()) * 200 > equity * 3:
        return False, "group_risk"
    return True, "accepted"

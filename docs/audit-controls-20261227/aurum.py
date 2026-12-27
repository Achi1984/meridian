"""Pure offline Aurum scenario replay. No adapter, broker or order interface."""

from fractions import Fraction as F
import re


def number(x, *, zero=False):
    if not isinstance(x, str) or not re.fullmatch(
        r"-?(0|[1-9][0-9]{0,20})(\.[0-9]{1,14})?", x
    ):
        raise ValueError("decimal string required")
    v = F(x)
    if v < 0 or (v == 0 and not zero):
        raise ValueError("positive number required")
    return v


def count(x):
    if type(x) != int or not 0 < x <= 10**12:
        raise ValueError("positive integer ticks required")
    return x


def name(x):
    if not isinstance(x, str) or not x.strip():
        raise ValueError("identifier")
    return x


def replay(case):
    """Single serialized event stream. On inconsistent state discard the entire run."""
    if (
        case["agent"],
        case["mode"],
        case["account_ccy"],
        case["quote_ccy"],
        case["symbol"],
    ) != ("Aurum", "demo", "USD", "USD", "XAUUSD"):
        raise ValueError("scope")
    if type(case["position"]) != int or case["position"] < 0:
        raise ValueError("long-only example")
    position = case["position"]
    step = number(case["step"])
    lot = number(case["units_per_lot"])
    minimum = count(case["minimum_ticks"])
    if not isinstance(case["pending"], list) or not isinstance(case["events"], list):
        raise ValueError("state must be explicit")
    live = {}
    bounds = {}
    used = set()
    for order in case["pending"]:
        key = name(order["id"])
        if key in used or order["side"] not in ("add", "reduce"):
            raise ValueError("invalid pending")
        if order["side"] == "add":
            bounds[key] = number(order["max_price"])
        elif order.get("reduce_only") is not True:
            raise ValueError("pending reduction not guaranteed")
        live[key] = (order["side"], count(order["ticks"]))
        used.add(key)

    def pending(side):
        return sum(n for kind, n in live.values() if kind == side)

    if pending("reduce") > position:
        raise ValueError("over-reserved reductions")
    trace = []
    clock = -1
    seen = set()
    for e in case["events"]:
        uid = name(e["event"])
        if uid in seen or count(e["time"]) < clock:
            raise ValueError("duplicate or reversed event")
        seen.add(uid)
        clock = e["time"]
        key = name(e["id"])
        action = e["action"]
        accepted = 0
        if action in ("cancel", "fill"):
            if key not in live:
                raise ValueError("unknown reservation")
            side, left = live.pop(key)
            if action == "fill":
                qty = count(e["ticks"])
                if qty > left:
                    raise ValueError("overfill")
                position += qty if side == "add" else -qty
                if qty < left:
                    live[key] = (side, left - qty)
            if key not in live:
                bounds.pop(key, None)
            reason = action
        elif action in ("add", "reduce"):
            if key in used:
                raise ValueError("duplicate order id")
            used.add(key)
            requested = count(e["ticks"])
            reason = "capacity"
            if action == "reduce":
                if e.get("reduce_only") is not True:
                    raise ValueError("reduce-only required")
                capacity = position - pending("reduce")
            else:
                capacity = 0
                try:
                    snapshot = e["snapshot"]
                    if (
                        snapshot["complete"] is not True
                        or count(snapshot["asof"]) != clock
                    ):
                        raise ValueError("stale or incomplete")
                    limits = snapshot["other_caps_usd"]
                    if not isinstance(limits, list):
                        raise ValueError("limit list required")
                    cap = min(
                        F(40000),
                        number(snapshot["balance"]) * F(2, 5),
                        *(number(x, zero=True) for x in limits)
                    )
                    price = number(snapshot["max_price"])
                    if price < number(snapshot["mark"]):
                        raise ValueError("price below mark")
                    reserved = sum(
                        max(price, bounds[k]) * n
                        for k, (side, n) in live.items()
                        if side == "add"
                    )
                    capacity = max(
                        0, (cap / (lot * step) - reserved) // price - position
                    )
                except (KeyError, ValueError, TypeError):
                    reason = "missing_or_invalid"
            qty = min(requested, capacity)
            if qty >= minimum:
                if action == "add":
                    bounds[key] = price
                accepted = qty
                live[key] = (action, qty)
                reason = "reserved" if qty == requested else "trimmed"
        else:
            raise ValueError("invalid event")
        trace.append(
            [uid, reason, accepted, position, pending("add"), pending("reduce")]
        )
    return trace

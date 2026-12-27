"""Synthetic-only independent checks for M19.183 ledger rows."""

import math
from collections import defaultdict

LIMIT = 1796083200000
DAY = 86400000
ROTATION_SYMBOLS = frozenset(("ADA", "DOGE", "ETH", "SOL", "XRP"))
FIELDS = frozenset((
    "entry", "exit", "symbol", "qty", "price_in", "price_out",
    "fees", "funding", "net",
))
TOLERANCE = 1e-7


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid " + name)
    try:
        result = float(value)
    except (OverflowError, ValueError):
        raise ValueError("invalid " + name) from None
    if not math.isfinite(result):
        raise ValueError("invalid " + name)
    return result


def _near_integer(value, unit):
    units = value / unit
    return abs(units - round(units)) <= 1e-9


def verify(rows, bp):
    """Validate completed long-only exit slices; return entry count and net."""
    if isinstance(bp, bool) or not isinstance(bp, int) or bp not in (7, 14):
        raise ValueError("bp")
    if not isinstance(rows, list):
        raise ValueError("rows")

    groups = {}
    exits_at = defaultdict(list)
    entries_at = defaultdict(list)
    total_net = []

    for row in rows:
        if not isinstance(row, dict) or row.keys() != FIELDS:
            raise ValueError("row fields")
        entry, exit_ = row["entry"], row["exit"]
        if (isinstance(entry, bool) or not isinstance(entry, int)
                or isinstance(exit_, bool) or not isinstance(exit_, int)
                or not 0 <= entry < exit_ < LIMIT):
            raise ValueError("time bounds")
        symbol = row["symbol"]
        if not isinstance(symbol, str) or (
                symbol != "ALGO" and symbol not in ROTATION_SYMBOLS):
            raise ValueError("symbol")
        qty = _number(row["qty"], "qty")
        price_in = _number(row["price_in"], "price_in")
        price_out = _number(row["price_out"], "price_out")
        fees = _number(row["fees"], "fees")
        funding = _number(row["funding"], "funding")
        net = _number(row["net"], "net")
        if qty <= 0 or price_in <= 0 or price_out <= 0 or fees < 0:
            raise ValueError("amount bounds")
        if symbol == "ALGO" and not _near_integer(qty, 10):
            raise ValueError("ALGO lot")
        if symbol != "ALGO":
            if entry % DAY != 15 * 60 * 1000 or exit_ != entry + DAY:
                raise ValueError("rotation timing")

        expected_fees = qty * (price_in + price_out) * bp / 10000
        expected_net = qty * (price_out - price_in) - fees - funding
        if abs(fees - expected_fees) > TOLERANCE:
            raise ValueError("fees")
        if abs(net - expected_net) > TOLERANCE:
            raise ValueError("net")

        key = (entry, symbol)
        group = groups.get(key)
        if group is None:
            group = {
                "entry": entry,
                "symbol": symbol,
                "price_in": price_in,
                "qty_parts": [],
                "end": exit_,
                "reserve_parts": [],
                "sleeve": "algo" if symbol == "ALGO" else "rotation",
            }
            groups[key] = group
            entries_at[entry].append(key)
        elif abs(group["price_in"] - price_in) > TOLERANCE:
            raise ValueError("inconsistent entry")
        group["qty_parts"].append(qty)
        group["end"] = max(group["end"], exit_)
        reserve = qty * price_in * (1 + bp / 10000)
        group["reserve_parts"].append(reserve)
        total_net.append(net)
        exits_at[exit_].append((key, reserve, net))

    by_sleeve = defaultdict(list)
    for key, group in groups.items():
        group["qty"] = math.fsum(group.pop("qty_parts"))
        group["reserve"] = math.fsum(group.pop("reserve_parts"))
        if group["symbol"] == "ALGO" and not _near_integer(group["qty"], 10):
            raise ValueError("ALGO entry lot")
        if group["sleeve"] == "rotation" and group["end"] != group["entry"] + DAY:
            raise ValueError("rotation duration")
        by_sleeve[group["sleeve"]].append((group["entry"], group["end"], key))
    for intervals in by_sleeve.values():
        intervals.sort()
        if any(previous[1] > current[0]
               for previous, current in zip(intervals, intervals[1:])):
            raise ValueError("overlapping sleeve entries")

    times = sorted(set(entries_at) | set(exits_at))
    cash = 1000.0
    active = {}
    for timestamp in times:
        closing = defaultdict(lambda: [[], []])
        for key, reserve, net in exits_at[timestamp]:
            closing[key][0].append(reserve)
            closing[key][1].append(net)
        for key, (reserves, nets) in closing.items():
            if key not in active:
                raise ValueError("exit without open entry")
            group = groups[key]
            active[key] -= math.fsum(reserves)
            cash += math.fsum(nets)
            if active[key] < -TOLERANCE:
                raise ValueError("over-released reserve")
            if timestamp == group["end"]:
                if abs(active[key]) > TOLERANCE:
                    raise ValueError("unreleased reserve")
                del active[key]

        opening = entries_at[timestamp]
        if not opening:
            continue
        cap = min(1000.0, cash)
        if cap <= 0:
            raise ValueError("insolvent account")
        proposed = defaultdict(float)
        for key in opening:
            group = groups[key]
            proposed[group["sleeve"]] += group["reserve"]
        current = defaultdict(float)
        for key, reserve in active.items():
            current[groups[key]["sleeve"]] += reserve
        for sleeve, reserve in proposed.items():
            if current[sleeve] + reserve > cap * 0.5 + TOLERANCE:
                raise ValueError("sleeve budget")
        if math.fsum(active.values()) + math.fsum(proposed.values()) > cap + TOLERANCE:
            raise ValueError("account budget")
        for key in opening:
            active[key] = groups[key]["reserve"]

    if active:
        raise ValueError("unclosed entries")
    return len(groups), math.fsum(total_net)

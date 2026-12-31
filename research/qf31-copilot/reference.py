"""Independent, synthetic-only reference for the QF31–35 edge cases."""

from decimal import Decimal as D
from itertools import groupby


def variance_at(closures, arm, entry, order):
    if order not in ("reported", "exit"):
        raise ValueError("order must be reported or exit")
    if any(row["nominal"] <= 0 or row["reported"] < row["exit"] for row in closures):
        raise ValueError("invalid closure")
    if len({row["id"] for row in closures}) != len(closures):
        raise ValueError("duplicate closure id")
    variance = D("0.0001")
    eligible = [
        row for row in closures
        if row["arm"] == arm and row["exit"] < entry and row["reported"] < entry
    ]
    other = "exit" if order == "reported" else "reported"
    for row in sorted(eligible, key=lambda row: (row[order], row[other], row["id"])):
        r = row["net"] / row["nominal"]
        variance = D("0.94") * variance + D("0.06") * r * r
    return variance


def factor_at(closures, arm, entry, order):
    return min(D(1), D("0.01") / variance_at(closures, arm, entry, order).sqrt())


def stress_net(net, fees, slippage, funding):
    return net - fees - slippage - max(funding, D(0))


def allocate(requests, limit=D(1000)):
    if limit < 0 or any(row["nominal"] < 0 or row["exit"] <= row["entry"] for row in requests):
        raise ValueError("invalid request")
    if len({row["id"] for row in requests}) != len(requests):
        raise ValueError("duplicate request id")
    active = []
    allocations = {}
    occupancy = {}
    for time, group in groupby(sorted(requests, key=lambda row: (row["entry"], row["id"])),
                               key=lambda row: row["entry"]):
        active = [position for position in active if position["exit"] > time]
        batch = list(group)
        used = sum((position["allocated"] for position in active), D(0))
        total = sum((request["nominal"] for request in batch), D(0))
        ratio = min(D(1), max(D(0), limit - used) / total) if total else D(0)
        for request in batch:
            amount = request["nominal"] * ratio
            allocations[request["id"]] = amount
            if amount:
                active.append({"exit": request["exit"], "allocated": amount})
        occupancy[time] = sum((position["allocated"] for position in active), D(0))
    return allocations, occupancy

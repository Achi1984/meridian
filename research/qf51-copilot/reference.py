"""Synthetic, offline QF51–54 reference; not an execution or trading system.

Inputs are requests with id, asset, entry, exit, nominal, factor, price and
side (+1 long, -1 short), and synchronized price snapshots keyed by time.
Nominal, factor, price and snapshot prices are Decimal values. Each snapshot
must include every asset still open or receiving a nonzero allocation at that
time. No prices are carried forward. The original, externally supplied EWMA
factor is used even when earlier hypothetical requests were rejected.
"""

from decimal import Decimal as D, ROUND_CEILING, ROUND_DOWN
from itertools import groupby


LOSS_LIMIT = D("10")
STRESS_RATE = D("0.055")
NOMINAL_LIMIT = LOSS_LIMIT / STRESS_RATE
ZERO = D(0)
PRECISION = D("0.000000000000000001")


def _decimal(value, minimum, maximum=None):
    return (isinstance(value, D) and value.is_finite() and value >= minimum
            and (maximum is None or value <= maximum))


def scaled_net(nominal, allocated, net, fees, slippage, funding):
    """Scale original net and QF31's additional cost stress linearly."""
    values = (nominal, allocated, net, fees, slippage, funding)
    if (any(not isinstance(v, D) or not v.is_finite() for v in values)
            or nominal <= 0 or allocated < 0 or allocated > nominal
            or fees < 0 or slippage < 0):
        raise ValueError("invalid nominal or cost")
    ratio = allocated / nominal
    return net * ratio, (net - fees - slippage - max(funding, ZERO)) * ratio


def simulate(requests, snapshots):
    """Allocate batches, mark open price losses and latch the flat-reset lock.

    All events at a timestamp use one snapshot. Exits release first, then open
    positions are marked and the lock is checked before the entire entry batch.
    New positions are marked as well; their losses affect subsequent batches,
    not the already admitted simultaneous batch. The fixed nominal stress cap
    is not reduced by current PnL. Individual losses are summed without
    offsetting profitable positions. Allocations round down and individual
    losses round up to 1e-18 USDT. Returns a trace, never forced exits.
    """
    ids = set()
    for row in requests:
        if (row["id"] in ids or not row["asset"] or row["entry"] >= row["exit"]
                or not _decimal(row["nominal"], ZERO)
                or not _decimal(row["factor"], ZERO, D(1))
                or not _decimal(row["price"], ZERO) or row["price"] == ZERO
                or row["side"] not in (-1, 1)):
            raise ValueError("invalid request")
        ids.add(row["id"])
    for prices in snapshots.values():
        if any(not _decimal(price, ZERO) or price == ZERO for price in prices.values()):
            raise ValueError("invalid snapshot price")

    batches = {
        time: list(batch) for time, batch in groupby(
            sorted(requests, key=lambda row: (row["entry"], row["id"])),
            key=lambda row: row["entry"])
    }
    times = sorted(set(snapshots) | set(batches) | {row["exit"] for row in requests})
    active = []
    allocations = {row["id"]: ZERO for row in requests}
    trace = []
    locked = False

    def losses(time):
        by_asset = {}
        prices = snapshots.get(time, {})
        for position in active:
            asset = position["asset"]
            if asset not in prices:
                raise ValueError(f"missing synchronized price for {asset} at {time}")
            change = position["side"] * (prices[asset] - position["price"])
            loss = max(ZERO, -change * position["allocated"] / position["price"])
            loss = loss.quantize(PRECISION, rounding=ROUND_CEILING)
            by_asset[asset] = by_asset.get(asset, ZERO) + loss
        return by_asset

    for time in times:
        active = [position for position in active if position["exit"] > time]
        if not active:
            locked = False
        before = losses(time)
        if sum(before.values(), ZERO) >= LOSS_LIMIT:
            locked = True
        blocked_by_loss = locked
        occupied = {position["asset"] for position in active}
        groups = {}
        for row in batches.get(time, []):
            if not locked and row["asset"] not in occupied:
                groups.setdefault(row["asset"], []).append(row)

        used = sum((position["allocated"] for position in active), ZERO)
        available = max(ZERO, NOMINAL_LIMIT - used)
        demands = {
            asset: [row["nominal"] * row["factor"] for row in group]
            for asset, group in groups.items()
        }
        lots = {asset: max(values) for asset, values in demands.items()}
        total = sum(lots.values(), ZERO)
        ratio = min(D(1), available / total) if total else ZERO
        for asset in sorted(groups):
            values = demands[asset]
            group_total = sum(values, ZERO)
            for row, demand in zip(groups[asset], values):
                amount = lots[asset] * ratio * demand / group_total if group_total else ZERO
                amount = amount.quantize(PRECISION, rounding=ROUND_DOWN)
                allocations[row["id"]] = amount
                if amount:
                    active.append({**row, "allocated": amount})
        after = losses(time)
        if sum(after.values(), ZERO) >= LOSS_LIMIT:
            locked = True
        trace.append({
            "time": time, "loss_by_asset": after,
            "open_loss": sum(after.values(), ZERO),
            "warning": sum(after.values(), ZERO) >= LOSS_LIMIT,
            "locked": locked, "blocked_by_loss": blocked_by_loss,
            "occupied": sum((position["allocated"] for position in active), ZERO),
        })
    return allocations, trace

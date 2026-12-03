"""Measure observed intraday drawdown from archived short-radar.json snapshots.

Run with a Vienna ISO date followed by snapshot file paths from one continuous
paper campaign. Amounts are cumulative PnL in USDT before funding. Deposits,
starting capital and intrabar extremes are outside the journal.
"""

import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from fib_daytrader_snapshot import number, position_valuation, timestamp, display_timestamp


BAR_MS = 15 * 60 * 1000


def observation(snapshot):
    market = snapshot.get("marketTrend") or {}
    bot = market.get("daytrader") or {}
    realized = number(bot.get("realizedBeforeFundingUSDT"))
    bar = market.get("closedAt")
    collected = snapshot.get("asOf")
    if realized is None or not timestamp(bar) or not timestamp(collected):
        return None
    if bar % BAR_MS or not bar <= collected < bar + BAR_MS:
        return None
    if "position" in bot:
        value = position_valuation(bot["position"])
        if value is None or not bar <= value["at"] < bar + BAR_MS:
            return None
        return value["at"], realized + value["pnl"]
    # On a closing scan the quote can arrive after collection began.
    trades = bot.get("trades", [])
    if not isinstance(trades, list):
        return None
    times = [collected]
    for trade in trades:
        fills = trade.get("fills") if isinstance(trade, dict) else None
        if not isinstance(fills, list) or not fills:
            return None
        for fill in fills:
            if not isinstance(fill, dict) or not timestamp(fill.get("at")):
                return None
            times.append(fill["at"])
    observed = max(times)
    return (observed, realized) if observed < bar + BAR_MS else None


def analyze(paths, day):
    points = {}
    unknown = 0
    for path in paths:
        snapshot = json.loads(path.read_text())
        moment = timestamp(snapshot.get("asOf"))
        if moment is None:
            raise ValueError(f"{path}: missing snapshot time")
        if moment.date() != day:
            continue
        point = observation(snapshot)
        if point is None:
            unknown += 1
            continue
        at, equity = point
        if timestamp(at).date() != day:
            continue
        if at in points and points[at] != equity:
            raise ValueError(f"{path}: conflicting values at {at}")
        points[at] = equity
    ordered = sorted(points.items())
    if len(ordered) < 2:
        raise ValueError("at least two distinct valued observations required")
    peak_at, peak = ordered[0]
    worst = Decimal(0)
    interval = None
    for at, equity in ordered:
        if equity > peak:
            peak_at, peak = at, equity
        if peak - equity > worst:
            worst = peak - equity
            interval = (peak_at, at)
    return ordered, unknown, worst, interval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("snapshots", type=Path, nargs="+")
    args = parser.parse_args()
    points, unknown, loss, interval = analyze(args.snapshots, args.day)
    print(f"{len(points)} distinct valuations; {unknown} unvalued snapshots")
    print(f"Coverage: {display_timestamp(points[0][0])} to {display_timestamp(points[-1][0])}")
    gap = max(b[0] - a[0] for a, b in zip(points, points[1:]))
    print(f"Largest observation gap: {gap / 60000:.1f} minutes")
    print(f"Observed peak-to-trough drawdown before funding: {loss:.6f} USDT")
    if interval:
        print("Peak and trough:", *(display_timestamp(at) for at in interval))


if __name__ == "__main__":
    main()

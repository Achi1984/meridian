"""Research replay. Pass three Binance Vision archive roots (BTC, ETH, SOL).
Each root contains klines/ (USD-M 1h monthly ZIPs) and fundingRate/.
Prints period results in USDT and percent. No order endpoints.
"""
import argparse
import csv
from datetime import datetime, timezone
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

CAPITAL = 1000 / 3


def hour(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() / 3600)


def archive(root, kind):
    records = {}
    for path in sorted((root / kind).glob("*.zip")):
        with ZipFile(path) as zipped, zipped.open(zipped.namelist()[0]) as raw:
            for row in csv.reader(TextIOWrapper(raw)):
                if not row[0].isdigit():
                    continue
                stamp = int(row[0]) // 3_600_000
                if stamp in records:
                    raise ValueError(f"Duplicate {kind} record at {stamp}")
                records[stamp] = (tuple(map(float, row[1:5])) if kind == "klines"
                                  else float(row[2]))
    return records


def breakout(bars, t):
    end = t - 5
    ranges = []
    for block in range(4):
        window = [bars[end - 72 * block - i] for i in range(1, 73)]
        ranges.append((min(bar[2] for bar in window), max(bar[1] for bar in window)))
    widths = [high / low - 1 for low, high in ranges]
    low, high = ranges[0]
    close = bars[t - 2][3]
    if widths[0] < min(widths[1:]):
        if close > high:
            return 1, low
        if close < low:
            return -1, high
    return 0, 0


def replay(bars, funding, start, end, mode, cost):
    cash, quantity = CAPITAL, 0
    series = []
    pending = False
    for t in range(start, end):
        opening, high, low, close = bars[t]
        if t % 8 == 0 and t not in funding:
            raise ValueError("Missing expected funding")
        cash -= quantity * opening * funding.get(t, 0)
        if quantity and pending:
            pending = False
            ceiling = 3 if mode == "control" else 2
            if 0 < side * (opening - entry) < ceiling * risk:
                add = quantity / 2
                cash -= abs(add) * opening * cost
                average = (quantity * average + add * opening) / (quantity + add)
                quantity += add
                stop = average
        if not quantity and t % 4 == 1:
            side, stop = breakout(bars, t)
            risk = side * (opening - stop)
            if side and risk > 0:
                budget = CAPITAL if mode == "fixed" else cash
                quantity = side * min(.01 * budget / risk, cash / opening)
                cash -= abs(quantity) * opening * cost
                entry = average = opening
                pending = armed = partial = False
        if quantity:
            target = entry + side * risk * (3 if mode == "control" else 2)
            stop_hit = low <= stop if side > 0 else high >= stop
            take_hit = high >= target if side > 0 else low <= target
            amount = 0
            if stop_hit:
                price = min(opening, stop) if side > 0 else max(opening, stop)
                amount = quantity
            elif take_hit and not partial:
                price = target
                amount = quantity if mode == "control" else quantity / 2
                partial = True
                armed = True
                pending = False
            if amount:
                cash += amount * (price - average) - abs(amount) * price * cost
                quantity -= amount
            if quantity and partial:
                extreme = high if side > 0 else low
                stop = side * max(side * stop, side * average, side * extreme - risk)
            elif quantity and not armed and side * (close - entry) >= risk:
                pending = armed = True
                stop = entry
        net = cash
        if quantity:
            net += quantity * (close - average) - abs(quantity) * close * cost
        series.append(net)
    return series


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs=3)
    args = parser.parse_args()
    feeds = [(archive(root, "klines"), archive(root, "fundingRate")) for root in args.roots]
    for start, end in [("2023-02-06","2024-01-01"), ("2024-02-05","2025-01-01"),
                       ("2025-01-01","2026-01-01"), ("2026-01-01","2026-11-01")]:
        for mode, cost in [("control",.0008), ("fixed",.0008), ("compound",.0008), ("compound",.0016)]:
            a, b = hour(start), hour(end)
            balances = [replay(*feed, a, b, mode, cost) for feed in feeds]
            peak, drawdown = 1000, 0
            monday = 1000 if a % 168 == 96 else None
            weeks = []
            for t, accounts in enumerate(zip(*balances), a):
                net = sum(accounts)
                peak = max(peak, net)
                drawdown = max(drawdown, 1 - net / peak)
                if (t + 1) % 168 == 96:
                    if monday is not None:
                        weeks.append(100 * (net / monday - 1))
                    monday = net
            print(start, mode, cost, round(net-1000,2), round(100*drawdown,2),
                  len(weeks), round(max(weeks),2), round(min(weeks),2), sum(w>=8 for w in weeks))


if __name__ == "__main__":
    main()

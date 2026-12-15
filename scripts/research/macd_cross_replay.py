"""BTC 15m MACD crossover replay, no orders. Supply --end-ms for a reproducible window."""
import argparse
import json
import time
from statistics import median
from volume_replay import BAR, DAY_FEE, DAY_NOTIONAL, IMPACT, history

WARMUP = 200


def crossover_signals(bars):
    """Return confirmed MACD crossover close times and directions."""
    if not bars:
        return {}
    if int(bars[0][0]) % BAR or any(
            int(current[0]) != int(previous[0]) + BAR
            for previous, current in zip(bars, bars[1:])):
        raise ValueError("non-contiguous MACD bars")
    fast = slow = float(bars[0][4])
    signal = previous = 0.0
    crossings = {}
    for i, bar in enumerate(bars):
        last = float(bar[4])
        fast += (last - fast) * 2 / 13
        slow += (last - slow) * 2 / 27
        macd = fast - slow
        signal += (macd - signal) * 2 / 10
        difference = macd - signal
        if i >= WARMUP:
            if previous <= 0 < difference:
                crossings[int(bar[0]) + BAR] = 1
            elif previous >= 0 > difference:
                crossings[int(bar[0]) + BAR] = -1
        previous = difference
    return crossings


def simulate(bars, volume_filter):
    crossings = crossover_signals(bars)
    side = pending = 0
    allowed = False
    entry = stop = 0.0
    trades = []

    def close(raw, reason, stamp):
        exit_price = raw * (1 - side * IMPACT)
        quantity = DAY_NOTIONAL / entry
        gross = quantity * side * (raw - entry / (1 + side * IMPACT))
        net = quantity * (side * (exit_price - entry) - DAY_FEE * (entry + exit_price))
        trades.append(dict(side=side, bar=stamp, reason=reason, gross=gross, net=net))

    for i, bar in enumerate(bars):
        stamp = int(bar[0])
        opening, high, low, last = map(float, bar[1:5])
        if pending and side == -pending:
            close(opening, "cross", stamp)
            side = 0
        if pending and not side and allowed:
            side = pending
            entry = opening * (1 + side * IMPACT)
            stop = entry * (1 - side * .01)
        if side == 1 and low <= stop:
            close(min(opening, stop), "stop", stamp)
            side = 0
        elif side == -1 and high >= stop:
            close(max(opening, stop), "stop", stamp)
            side = 0
        pending = crossings.get(stamp + BAR, 0)
        if i >= WARMUP:
            allowed = not volume_filter or float(bar[7]) >= median(float(b[7]) for b in bars[i-20:i])
    return dict(closed=len(trades), winners=sum(t["net"] > 0 for t in trades),
                netBeforeFunding=sum(t["net"] for t in trades), gross=sum(t["gross"] for t in trades),
                openSide=side, trades=trades)


def replay(end):
    start = end - 7 * 96 * BAR
    first = start - WARMUP * BAR
    rows = history("BTC", "15m", first, end)
    missing = [stamp for stamp in range(first, end, BAR) if stamp not in rows]
    if missing:
        raise ValueError(f"missing MACD bar at {missing[0]} ({len(missing)} missing)")
    bars = [rows[t] for t in range(first, end, BAR)]
    return dict(start=start, end=end, baseline=simulate(bars, False), volume=simulate(bars, True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end-ms", type=int, default=int(time.time()*1000)//BAR*BAR)
    end = parser.parse_args().end_ms
    if end % BAR or end > int(time.time()*1000):
        parser.error("end must be a completed quarter-hour boundary")
    print(json.dumps(replay(end), allow_nan=False))

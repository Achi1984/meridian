"""Replay the BTC scalp hold comparison on the same closed OKX minutes.

Example: python scripts/research/replay_scalp_holds.py --end 2026-11-30T18:30:00Z --days 7
The end is exclusive. Results use the production paper model and exclude funding.
"""
import argparse
import json
from datetime import datetime, timezone

from btc_scalp_paper import FEE, IMPACT, M, candles, signal, step


def portfolio(start):
    return dict(balance=1000.0, closed=0, nextEntry=start, trades=[])


def confirmed_breakout(history):
    """Require the following minute to close beyond the original breakout level."""
    side = signal(history[:-1])
    prior = history[:-2]
    confirmation_close = history[-1][3]
    if side == 1 and confirmation_close > max(bar[1] for bar in prior):
        return 1
    if side == -1 and confirmation_close < min(bar[2] for bar in prior):
        return -1
    return 0


def replay(data, start, end, confirm=False):
    if start >= end or start % M or end % M:
        raise ValueError("use a non-empty interval aligned to whole minutes")
    lookback = 22 if confirm else 21
    entry_signal = confirmed_breakout if confirm else signal
    for minute in range(start - lookback*M, end, M):
        if minute not in data:
            raise ValueError(f"missing confirmed minute {minute}")
    arms = {hold: portfolio(start) for hold in (10, 20)}
    totals = {hold: dict(fees=0.0, impact=0.0, wins=0, exits={}) for hold in arms}
    for minute in range(start, end, M):
        side = entry_signal([data[t] for t in range(minute-lookback*M, minute, M)])
        for hold, arm in arms.items():
            closed = arm["closed"]
            step(arm, minute, data[minute], side, hold)
            if arm["closed"] == closed:
                continue
            trade = arm["trades"][-1]
            entry, exit_price, direction = trade["entry"], trade["exit"], trade["side"]
            quantity = 100 / entry  # Same fixed USDT notional as btc_scalp_paper.step.
            raw_entry = entry / (1 + direction*IMPACT)
            raw_exit = exit_price / (1 - direction*IMPACT)
            metrics = totals[hold]
            metrics["fees"] += quantity * FEE * (entry + exit_price)
            metrics["impact"] += quantity * direction * ((entry-raw_entry) + (raw_exit-exit_price))
            metrics["wins"] += int(trade["pnl"] > 0)
            exits = metrics["exits"]
            exits[trade["reason"]] = exits.get(trade["reason"], 0) + 1
    for hold, metrics in totals.items():
        arm = arms[hold]
        net = arm["balance"] - 1000
        position = arm.get("position")
        open_net = 0.0
        if position:
            entry, direction = position["entry"], position["side"]
            mark = data[end-M][3] * (1 - direction*IMPACT)
            open_net = 100/entry * (direction*(mark-entry) - FEE*(entry+mark))
        metrics.update(closed=arm["closed"], realizedNetUSDT=net, openNetAtLastCloseUSDT=open_net,
                       grossOnSameFillsUSDT=net + metrics["fees"] + metrics["impact"],
                       openPosition=arm.get("position"))
    return dict(start=start, endExclusive=end, minutes=(end-start)//M, arms=totals,
                entryRule="confirmed" if confirm else "immediate",
                basis="USDT, realized before funding; modeled fills from OKX BTC-USDT-SWAP minute bars")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end", required=True, help="exclusive end with timezone, aligned to a minute")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--confirm", action="store_true", help="wait for a second close beyond the breakout level")
    args = parser.parse_args()
    end_time = datetime.fromisoformat(args.end.replace("Z", "+00:00"))
    if (args.days < 1 or end_time.tzinfo is None or end_time.second or end_time.microsecond
            or end_time > datetime.now(timezone.utc)):
        parser.error("supply positive days and a past whole-minute end with timezone")
    end = int(end_time.timestamp()) * 1000
    start = end - args.days*1440*M
    lookback = 22 if args.confirm else 21
    print(json.dumps(replay(candles(start-lookback*M, end), start, end, args.confirm), indent=2, allow_nan=False))

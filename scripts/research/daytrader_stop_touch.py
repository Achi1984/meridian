#!/usr/bin/env python3
"""Check a fixed, already active stop against a saved OKX 1m trade-candle response."""
import argparse
import json
from pathlib import Path

from btc_daytrader_exit_replay import decimal, timestamp

MINUTE = 60_000


def stop_touch(document, side, stop, activated_at, until):
    stop = decimal(stop)
    if side not in ("long", "short") or stop is None or stop <= 0:
        raise ValueError("expected long or short and a positive stop")
    if timestamp(activated_at) is None or timestamp(until) is None or until <= activated_at:
        raise ValueError("expected activation and later observation cutoff in epoch milliseconds")
    if isinstance(document, dict):
        if str(document.get("code")) != "0":
            raise ValueError("unsuccessful OKX response")
        document = document.get("data")
    if not isinstance(document, list):
        raise ValueError("expected OKX 1m trade-candle array")

    start = activated_at // MINUTE * MINUTE
    end = until // MINUTE * MINUTE
    candles = {}
    for row in document:
        if not isinstance(row, list) or len(row) != 9 or not str(row[0]).isascii() or not str(row[0]).isdigit():
            raise ValueError("invalid OKX candle")
        at = int(row[0])
        if at % MINUTE:
            raise ValueError("unaligned candle opening timestamp")
        if not start <= at < end or row[8] != "1":
            continue
        opening, high, low, close, volume = map(decimal, row[1:6])
        if (None in (opening, high, low, close, volume) or volume < 0
                or not 0 < low <= min(opening, close) <= max(opening, close) <= high):
            raise ValueError("invalid OHLC or volume")
        candle = (opening, high, low, close, volume)
        if at in candles and candles[at] != candle:
            raise ValueError("conflicting completed candles")
        candles[at] = candle

    partial = "not_applicable" if start == activated_at else "unavailable"
    first_touch = None
    gap = None
    missing = 0
    for at in range(start, end, MINUTE):
        if at not in candles:
            missing += 1
            if gap is None:
                gap = at
            continue
        _, high, low, _, volume = candles[at]
        reached = volume > 0 and (high >= stop if side == "short" else low <= stop)
        if at < activated_at:
            partial = "timing_unknown" if reached else "no_touch"
        elif reached and first_touch is None:
            first_touch = at

    return {
        "side": side, "stop": str(stop), "activatedAt": activated_at, "until": until,
        "activationMinute": partial, "completeCandles": len(candles),
        "missingCandles": missing, "firstMissingMinute": gap,
        "unobservedTailFrom": max(end, activated_at) if until > end else None,
        "confirmedTouchBarStart": first_touch,
        "confirmedTouchBarEndExclusive": first_touch + MINUTE if first_touch is not None else None,
        "earliestTouchBarKnown": first_touch is not None
        and (gap is None or gap > first_touch) and partial in ("not_applicable", "no_touch"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="saved OKX BTC-USDT-SWAP 1m trade candles")
    parser.add_argument("--side", choices=["long", "short"], required=True)
    parser.add_argument("--stop", required=True, help="fixed price in USDT")
    parser.add_argument("--activated-at", type=int, required=True, help="epoch milliseconds")
    parser.add_argument("--until", type=int, required=True, help="as-of time in epoch milliseconds")
    args = parser.parse_args()
    try:
        report = stop_touch(json.loads(args.input.read_text()), args.side, args.stop, args.activated_at, args.until)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

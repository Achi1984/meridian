"""Feed completed OKX XRP-USDT-SWAP bars to Meridian's forward paper comparison."""
import argparse
import json
import math
import time
from pathlib import Path

from okx_rejection_paper import read
from xrp_confirmation import advance, initial

SYMBOL = "XRP-USDT-SWAP"
HALF_HOUR = 1_800_000
MAX_FUNDING_GAP = 8 * 3_600_000


def history(endpoint, begin, end, timestamp, *, symbol=SYMBOL, **query):
    """Page backwards through the complete public interval [begin, end)."""
    cursor = end
    while cursor > begin:
        rows = read(endpoint, instId=symbol, after=cursor, limit=100, **query)
        if not rows:
            break
        oldest = min(timestamp(row) for row in rows)
        if oldest >= cursor:
            raise ValueError(f"{endpoint}: pagination stalled at {cursor}")
        for row in rows:
            if begin <= timestamp(row) < cursor:
                yield row
        cursor = oldest


def settled_funding(begin, end, expected, *, symbol=SYMBOL):
    if begin >= end:
        return {}, expected
    schedule = read("public/funding-rate", instId=symbol)
    next_due = int(schedule[0]["fundingTime"])
    if next_due < end:
        raise ValueError("Current funding schedule has not advanced to the processed boundary")
    rows = history("public/funding-rate-history", begin - MAX_FUNDING_GAP, end,
                   lambda row: int(row["fundingTime"]), symbol=symbol)
    rates = {int(row["fundingTime"]): float(row["realizedRate"]) for row in rows}
    previous = [stamp for stamp in rates if stamp <= begin]
    if not previous:
        raise ValueError("Missing preceding funding settlement")
    times = sorted(stamp for stamp in rates if stamp >= max(previous))
    if any(b - a > MAX_FUNDING_GAP for a, b in zip(times, times[1:])):
        raise ValueError("Gap in realized funding history")
    if times[-1] + MAX_FUNDING_GAP < end or any(
        begin <= due < end and due not in rates for due in expected
    ):
        raise ValueError("Expected funding settlement missing")
    # At activation shorten the unanchored interval by verifying every regular
    # eight-hour settlement. OKX can additionally settle at shorter intervals.
    first_regular = begin + (-begin % MAX_FUNDING_GAP)
    if any(stamp not in rates for stamp in range(first_regular, end, MAX_FUNDING_GAP)):
        raise ValueError("Regular settlement missing")
    events = {}
    for stamp, rate in sorted(rates.items()):
        if stamp < begin:
            continue
        marks = read("market/history-mark-price-candles", instId=symbol, bar="1m",
                     after=stamp + 60_000, limit=2)
        mark = next((float(r[1]) for r in marks if int(r[0]) == stamp and r[-1] == "1"), None)
        if mark is None or not math.isfinite(mark) or mark <= 0 or not math.isfinite(rate):
            raise ValueError(f"Missing confirmed funding mark or rate at {stamp}")
        events[stamp] = (rate, mark)
    outstanding = {due for due in expected if due >= end}
    outstanding.add(next_due)
    return events, sorted(outstanding)


def run(previous, now):
    end = now // HALF_HOUR * HALF_HOUR
    state = previous if previous is not None else initial(end + HALF_HOUR)
    begin = state["next_ms"]
    if begin >= end:
        return state
    rows = history("market/history-candles", begin, end, lambda r: int(r[0]), bar="30m")
    candles = {int(r[0]): [int(r[0]), *map(float, r[1:5])] for r in rows if r[-1] == "1"}
    bars = [candles[t] for t in range(begin, end, HALF_HOUR)]
    funding_begin = max(begin, state["start_ms"])
    funding, next_due = settled_funding(funding_begin, end, state.get("expected_funding_ms", []))
    advance(state, bars, funding)
    state["expected_funding_ms"] = next_due
    state["instrument"] = SYMBOL
    state["funding_basis"] = "OKX realized rate multiplied by 1-minute opening mark at settlement (paper approximation)"
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(args.previous.read_text()) if args.previous else None
    state = run(prior, int(time.time() * 1000))
    args.output.write_text(json.dumps(state, allow_nan=False, separators=(",", ":")) + "\n")

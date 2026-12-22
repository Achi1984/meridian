"""Offline sizing sensitivity for btc-compound-paper.json (closed trades only).

Run: python scripts/research/btc_size_paper.py /path/to/btc-compound-paper.json
Compare booked compound PnL with a challenger that halves the next exposure
after an adverse price move. Trigger uses only observed fill prices because
funding can be revised later. Assumes unchanged fills, linear costs, and the
ledger's booked amounts available on settlement. No rounding to venue lots.
"""
import argparse
import json
import math
from pathlib import Path

START = 1000.0


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Missing or non-finite numeric field")
    return value


def reconcile(value, expected):
    if abs(number(value) - number(expected)) > 1e-6:
        raise ValueError("Ledger mismatch or incompatible sizing")


def replay(bot, side):
    if side not in ("Long", "Short"):
        raise ValueError("Unexpected side")
    trades = bot["trades"]
    if bot["compound"]["closed"] != len(trades):
        raise ValueError("Incomplete history")
    booked = modeled = booked_peak = modeled_peak = START
    booked_dd = modeled_dd = 0.0
    last_seen = -1
    fraction = 1.0
    gaps, rows = [], []
    for trade in trades:
        start, end = number(trade["entryBar"]), number(trade["exitBar"])
        observed = number(trade["exitObservedAt"])
        if not last_seen < start <= end <= observed:
            raise ValueError("Previous exit not observed before entry or invalid timestamps")
        last_seen = observed
        entry, exit_price = number(trade["entry"]), number(trade["exit"])
        if min(entry, exit_price) <= 0:
            raise ValueError("Invalid fill")
        missing = trade["unverifiedFundingHours"]
        if not isinstance(missing, list) or any(
            not start <= number(hour) <= end for hour in missing
        ):
            raise ValueError("Invalid funding audit")
        if missing:
            gaps.append({"entryBar": start, "hours": missing})

        # Replay the same risk allocation per unit of equity on each side.
        for key in ("net", "fees", "funding"):
            reconcile(trade[key]["compound"], number(trade[key]["fixed"]) * booked / START)
        pnl = trade["net"]["compound"]
        candidate = trade["net"]["fixed"] * modeled / START * fraction
        rows.append({"entryBar": start, "riskFraction": fraction,
                     "bookedNetUSDT": pnl, "modeledNetUSDT": candidate})
        booked += pnl
        modeled += candidate
        if min(booked, modeled) <= 0:
            raise ValueError("Replay depleted")
        booked_peak = max(booked_peak, booked)
        modeled_peak = max(modeled_peak, modeled)
        booked_dd = max(booked_dd, 1 - booked / booked_peak)
        modeled_dd = max(modeled_dd, 1 - modeled / modeled_peak)
        adverse = exit_price > entry if side == "Short" else exit_price < entry
        fraction = 0.5 if adverse else 1.0

    if bot["position"] is None:
        reconcile(bot["compound"]["balance"], booked)
    return {
        "closed": len(rows), "openExcluded": bot["position"] is not None,
        "fundingStatus": "provisional" if gaps else ("verified" if rows else "no_trades"),
        "unverifiedFunding": gaps,
        "bookedNetUSDT": booked - START, "modeledNetUSDT": modeled - START,
        "bookedCloseDrawdownPct": booked_dd * 100,
        "modeledCloseDrawdownPct": modeled_dd * 100,
        "trades": rows,
    }


def compare(data):
    if data["instrument"] != "BTC-USDT-SWAP" or data["version"] != 1:
        raise ValueError("Unexpected paper ledger")
    return {"asOf": data["asOf"], "mode": "offline_paper",
            "results": {s: replay(data["bots"][s], s) for s in ("Long", "Short")}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(json.loads(args.ledger.read_text())), indent=2, allow_nan=False))

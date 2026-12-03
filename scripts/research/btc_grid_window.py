"""Offline frozen #1831 study. Input contract and CLI usage: --help."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time

from btc_grid_paper import BAR, FEE, SLIP, simulate

START = int(datetime(2026, 12, 2, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp() * 1000)
TRAIN_START = START - 7 * 86400000
TRAIN_BARS = 7 * 96
INITIAL_EQUITY = 1000


def validated_bars(document, as_of):
    if type(as_of) is not int or as_of < START:
        raise ValueError("No results before frozen start 2026-12-02T00:00:00Z")
    if not isinstance(document, dict) or document.get("instrument") != "BTC-USDT" or document.get("bar") != "15m":
        raise ValueError("Expected BTC-USDT spot 15m input")
    if document.get("market") != "spot":
        raise ValueError("Expected market=spot")
    rows = document.get("rows")
    if not isinstance(rows, list) or len(rows) > 2 * TRAIN_BARS:
        raise ValueError("Expected at most 1344 OHLC rows")
    bars, stamps, seen = [], [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each OHLC row must be an object")
        stamp = row.get("timestamp")
        if type(stamp) is not int or stamp % BAR:
            raise ValueError("timestamp must be an aligned integer Unix millisecond bar-open time")
        if stamp in seen:
            raise ValueError(f"Duplicate bar at {stamp}")
        seen.add(stamp)
        if not TRAIN_START <= stamp < END:
            raise ValueError(f"Bar outside frozen training/evaluation window: {stamp}")
        if row.get("closed") is not True or stamp + BAR > as_of:
            raise ValueError(f"Unclosed bar at {stamp}")
        values = [row.get(key) for key in ("open", "high", "low", "close")]
        if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0 for value in values):
            raise ValueError(f"OHLC must be finite positive numbers at {stamp}")
        o, high, low, close = values
        if not low <= min(o, close) <= max(o, close) <= high:
            raise ValueError(f"Inconsistent OHLC at {stamp}")
        stamps.append(stamp)
        bars.append(tuple(values))
    expected = list(range(TRAIN_START, min(as_of, END) // BAR * BAR, BAR))
    if stamps != expected:
        raise ValueError("Gap, missing history or out-of-order rows: require all completed bars from training start through as-of")
    return bars


def valuation(cash, btc, price):
    marked = cash + btc * price
    impact = btc * price * SLIP
    proceeds = btc * price - impact
    fee = proceeds * FEE
    liquidated = cash + proceeds - fee
    return {
        "cash": cash, "btc": btc,
        "markToMarket": {"equity": marked, "returnFraction": marked / INITIAL_EQUITY - 1},
        "hypotheticalLiquidation": {
            "equity": liquidated, "returnFraction": liquidated / INITIAL_EQUITY - 1,
            "exitImpact": impact, "exitFee": fee,
        },
    }


def evaluate(document, as_of, *, archive_at=None):
    bars = validated_bars(document, as_of)
    simulation = simulate(bars, include_accounts=True, start=START, archive_at=archive_at)
    # Boundary valuation is the last warmup close, before any evaluation bar.
    anchor = bars[TRAIN_BARS - 1][3]
    initial_btc = 500 / anchor
    price = bars[-1][3]
    hold = valuation(500, initial_btc, price)
    peak, drawdown, drawdown_fraction = INITIAL_EQUITY, 0., 0.
    for bar in bars[TRAIN_BARS:]:
        equity = 500 + initial_btc * bar[3]
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
        drawdown_fraction = max(drawdown_fraction, (peak - equity) / peak)
    hold.update(fills=0, cycles=0, fees=0., drawdown=drawdown,
                drawdownFraction=drawdown_fraction)
    arms = {"hold": hold}
    for name, account in simulation["accountStates"].items():
        arm = valuation(account["cash"], account["btc"], price)
        arm.update({key: account[key] for key in ("fills", "cycles", "fees", "drawdown", "drawdownFraction")})
        arms[name] = arm
    for arm in arms.values():
        for basis in ("markToMarket", "hypotheticalLiquidation"):
            result, baseline = arm[basis], hold[basis]
            result["vsHold"] = result["equity"] - baseline["equity"]
            result["excessReturnFraction"] = result["vsHold"] / INITIAL_EQUITY
            result["relativeReturnFraction"] = result["equity"] / baseline["equity"] - 1
    covered = simulation["bars"]
    return {
        "study": "1831-frozen-btc-spot-grid", "instrument": "BTC-USDT", "market": "spot", "bar": "15m",
        "trainingStart": TRAIN_START, "startInclusive": START, "endExclusive": END,
        "asOf": as_of, "phase": "final" if covered == TRAIN_BARS else "collecting",
        "barsCovered": covered, "barsExpected": TRAIN_BARS,
        "valuationAt": START + covered * BAR, "trainingBars": TRAIN_BARS,
        "initialInventory": {name: {"cash": 500, "btc": initial_btc} for name in arms},
        "anchorPrice": anchor, "markPrice": price,
        "assumptions": {
            "feeRate": FEE, "exitImpactRate": SLIP,
            "boundary": "Last warmup close; endowed inventory, no entry trade or fee",
            "liquidation": "Hypothetical only: BTC sold at mark*(1-exitImpactRate), fee on proceeds; cash uncharged",
            "drawdown": "Mark-to-market close-to-close, including initial equity; not intrabar",
            "cycles": "Fully sold prior buy lots; same-bar buys excluded",
        },
        "trainingFills": simulation["trainingFills"], "decisions": simulation["decisions"],
        "modelEvidence": "zero_fills" if arms["model"]["fills"] == 0 else "fills_observed",
        "arms": arms,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'JSON: {"instrument":"BTC-USDT","market":"spot","bar":"15m","rows":'
        '[{"timestamp":<Unix ms bar open>,"open":100,"high":101,"low":99,"close":100,"closed":true}, ...]}. '
        'Provide ordered contiguous bars from 2026-11-25T00:00Z through all closed bars at as-of, '
        'capped at 2026-12-09T00:00Z. Synthetic tests only until observations arrive. '
        'Collecting liquidation is provisional at valuationAt, never a final window result.'
    ))
    parser.add_argument("input", type=Path, help="Local JSON file; no network access or live report writes")
    parser.add_argument("--as-of", help="Historical UTC ISO timestamp ending in Z; defaults to now, never future")
    args = parser.parse_args()
    try:
        now = int(time.time() * 1000)
        as_of = now
        if args.as_of:
            if not args.as_of.endswith("Z"):
                raise ValueError("--as-of must be a UTC timestamp ending in Z")
            as_of = int(datetime.fromisoformat(args.as_of[:-1] + "+00:00").timestamp() * 1000)
            if as_of > now:
                raise ValueError("--as-of cannot be in the future")
        report = evaluate(json.loads(args.input.read_text()), as_of)
    except (ValueError, OSError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

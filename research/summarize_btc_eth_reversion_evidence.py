"""Reproduce the frozen BTC/ETH evidence from the original local bundle."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys
import types


INPUT_SHA256 = "9559fb0c5b0a1902bf8235fd5ab56698e4dc3d2abde08e30646af25368f11ac5"
REPLAY_SHA256 = "e2b001773cca676e80cbc1dfe5757eee3f088d1532dc268f50770a5b4f9dca52"
RULESET = "BTC-ETH-RELATIVE-MEAN-REVERSION-V1-FROZEN"
REPLAY = Path(__file__).with_name("btc_eth_relative_mean_reversion_v1.py")
FIELDS = (
    ("Signed price movement", "referenceMoveUSDT"),
    ("Base costs, before funding", "baseFillCashflowUSDT"),
    ("Stress costs, before funding", "stressFillCashflowUSDT"),
)


def checked_bytes(path, expected):
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: expected {expected}, got {actual}")
    return raw


def number(trade, field):
    value = trade[field]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Invalid {field} for {trade.get('id')}")
    return value


def summarize(result):
    if result.get("ruleset") != RULESET:
        raise ValueError("Unexpected replay ruleset")
    signals = [trade for trade in result["signalTrades"] if trade.get("exitAt") is not None]
    by_id = {trade["id"]: trade for trade in signals}
    if len(by_id) != len(signals):
        raise ValueError("Duplicate completed signal ID")
    table = []
    for label, field in FIELDS:
        values = [number(trade, field) for trade in signals]
        if not values:
            raise ValueError("No completed signals")
        table.append((label, sum(values), median(values), sum(value > 0 for value in values)))

    draws = []
    controls_complete = control_count = 0
    for draw in result["controlDraws"]:
        seen = set()
        differences = []
        for control in draw["trades"]:
            signal_id = control["matchedSignalId"]
            if signal_id not in by_id or signal_id in seen:
                raise ValueError(f"Invalid or duplicate matchedSignalId: {signal_id}")
            seen.add(signal_id)
            differences.append(number(by_id[signal_id], "baseFillCashflowUSDT")
                               - number(control, "baseFillCashflowUSDT"))
            control_count += 1
            controls_complete += control.get("netUSDT") is not None
        draws.append((draw["draw"], len(differences),
                      median(differences) if differences else None))
    available = [value for _, _, value in draws if value is not None]
    funding_complete = sum(trade.get("netUSDT") is not None for trade in signals)
    return {
        "completed": len(signals),
        "funding_complete": funding_complete,
        "control_count": control_count,
        "controls_funding_complete": controls_complete,
        "funding_status": ("COMPLETE" if funding_complete == len(signals)
                           and controls_complete == control_count else "MISSING_FUNDING"),
        "table": table,
        "draws": draws,
        "positive_draws": sum(value > 0 for value in available),
        "median_draw_medians": median(available) if available else None,
    }


def discrepancies(summary):
    expected_table = [("-38.89", "-0.19", 95), ("-100.31", "-0.48", 81),
                      ("-267.03", "-1.25", 52)]
    problems = []
    for (label, total, middle, positive), expected in zip(summary["table"], expected_table):
        actual = (f"{total:.2f}", f"{middle:.2f}", positive)
        if actual != expected:
            problems.append(f"{label}: expected {expected}, got {actual}")
    counts = [count for _, count, _ in summary["draws"]]
    checks = [
        ("completed signals", summary["completed"], 219),
        ("funding-complete signals", summary["funding_complete"], 0),
        ("funding-complete controls", summary["controls_funding_complete"], 0),
        ("number of draws", len(counts), 100),
        ("match count range", (min(counts), max(counts)) if counts else None, (203, 208)),
        ("positive draw medians", summary["positive_draws"], 86),
        ("median of draw medians", f"{summary['median_draw_medians']:.2f}"
         if summary["median_draw_medians"] is not None else None, "0.19"),
    ]
    for label, actual, expected in checks:
        if actual != expected:
            problems.append(f"{label}: expected {expected}, got {actual}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="original recorded input bundle")
    parser.add_argument("--replay", type=Path, default=REPLAY, help="exact frozen replay module")
    args = parser.parse_args()
    try:
        payload = json.loads(checked_bytes(args.input, INPUT_SHA256))
        source = checked_bytes(args.replay, REPLAY_SHA256)
        module = types.ModuleType("frozen_btc_eth_replay")
        exec(compile(source, str(args.replay), "exec"), module.__dict__)
        if module.RULESET != RULESET:
            raise ValueError("Unexpected replay module ruleset")
        result = module.replay(payload, seed=20261201, control_draws=100)
        summary = summarize(result)
        problems = discrepancies(summary)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Evidence unavailable: {error}", file=sys.stderr)
        return 2

    print(f"Completed signals: {summary['completed']}")
    print(f"Funding status: {summary['funding_status']} "
          f"({summary['funding_complete']}/{summary['completed']} signals, "
          f"{summary['controls_funding_complete']}/{summary['control_count']} controls complete); "
          "all table and paired values are pre-funding.")
    print("Paired medians are computed from matched trades regardless of funding completeness; "
          "they are not the replay's funding-complete net comparison.")
    print("| Scenario | Sum USDT | Median USDT | Positive |")
    print("|---|---:|---:|---:|")
    for label, total, middle, positive in summary["table"]:
        print(f"| {label} | {total:.2f} | {middle:.2f} | {positive} |")
    print("Draw | Matched | Median paired signal-minus-control USDT")
    for draw, count, value in summary["draws"]:
        print(f"{draw} | {count} | {value:.8f}" if value is not None
              else f"{draw} | {count} | unavailable")
    print(f"Positive draw medians: {summary['positive_draws']}/{len(summary['draws'])}")
    value = summary["median_draw_medians"]
    print(f"Median of draw medians: {value:.8f} USDT" if value is not None
          else "Median of draw medians: unavailable")
    print("Discrepancies: " + ("; ".join(problems) if problems else "none"))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

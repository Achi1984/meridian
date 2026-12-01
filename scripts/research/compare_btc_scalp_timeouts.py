"""Compare paired BTC scalper timeout exits from a local paper report."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path


UTC_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
ARMS = ("10", "20")
BAR_MS = 60_000
NOTIONAL_USDT = 100
FEE = 0.0008
IMPACT = 0.0005


def parse_utc(value):
    if not isinstance(value, str):
        raise ValueError("window bounds must be ISO-8601 UTC strings")
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("window bounds must be ISO-8601 UTC strings") from exc
    if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
        raise ValueError("window bounds must use UTC")
    return parsed.astimezone(timezone.utc)


def _epoch_microseconds(value):
    delta = value - UTC_EPOCH
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def _integer_timestamp(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _trade_key(trade):
    at = trade.get("at")
    entry = trade.get("entry")
    side = trade.get("side")
    exit_bar = trade.get("exitBar")
    exit_at = trade.get("exitAt")
    exit_price = trade.get("exit")
    pnl = trade.get("pnl")
    reason = trade.get("reason")
    if (
        not _integer_timestamp(at)
        or not _finite_number(entry)
        or entry <= 0
        or side not in (-1, 1)
        or isinstance(side, bool)
        or not _integer_timestamp(exit_bar)
        or exit_bar < at
        or ("exitAt" in trade and (not _integer_timestamp(exit_at) or exit_at < exit_bar))
        or not _finite_number(exit_price)
        or exit_price <= 0
        or not _finite_number(pnl)
        or not isinstance(reason, str)
        or not reason
    ):
        return None
    return at, side, entry


def _journal_coverage(state, start_us):
    trades = state["trades"]
    closed = state.get("closed")
    retained_times = [
        trade["at"]
        for trade in trades
        if isinstance(trade, dict) and _integer_timestamp(trade.get("at"))
    ]
    earliest = min(retained_times) if retained_times else None
    coverage = {
        "closed_count": closed if _integer_timestamp(closed) and closed >= 0 else None,
        "retained_count": len(trades),
        "truncated_closed_count": None,
        "earliest_retained_entry_at": earliest,
        "status": "unknown",
    }
    if not _integer_timestamp(closed) or closed < len(trades):
        return coverage
    truncated = closed - len(trades)
    coverage["truncated_closed_count"] = truncated
    if truncated == 0:
        coverage["status"] = "complete"
    elif earliest is not None and start_us >= earliest * 1000:
        coverage["status"] = "complete"
    else:
        coverage["status"] = "ambiguous_truncated_journal"
    return coverage


def _arm_rows(state, start_us, end_us):
    if not isinstance(state, dict) or not isinstance(state.get("trades"), list):
        raise ValueError("each timeout arm must contain a trades list")

    rows = {}
    incomplete = 0
    for trade in state["trades"]:
        if not isinstance(trade, dict):
            incomplete += 1
            continue
        at = trade.get("at")
        if not _integer_timestamp(at):
            incomplete += 1
            continue
        if not start_us <= at * 1000 <= end_us:
            continue
        key = _trade_key(trade)
        if key is None:
            incomplete += 1
            continue
        exit_at = trade.get("exitAt", trade["exitBar"] + BAR_MS)
        if exit_at * 1000 > end_us:
            if trade["exitBar"] * 1000 <= end_us:
                incomplete += 1
            continue
        if not start_us <= key[0] * 1000 <= end_us or not start_us <= exit_at * 1000 <= end_us:
            continue
        rows.setdefault(key, []).append(trade)

    position = state.get("position")
    if position is not None:
        if not isinstance(position, dict) or not _integer_timestamp(position.get("at")):
            incomplete += 1
        elif start_us <= position["at"] * 1000 <= end_us:
            incomplete += 1
    return rows, incomplete, _journal_coverage(state, start_us)


def _cost_attribution(trades):
    """Reverse the scalper's modeled impact on both prices, holding its quantity fixed."""
    gross_moves, impact_costs, fee_costs, nets = [], [], [], []
    unsupported = mismatched = 0
    for trade in trades:
        if trade["reason"] not in ("stop", "target", "timeout"):
            unsupported += 1
            continue
        entry, exit_price, side = trade["entry"], trade["exit"], trade["side"]
        quantity = NOTIONAL_USDT / entry
        raw_entry = entry / (1 + side * IMPACT)
        raw_exit = exit_price / (1 - side * IMPACT)
        gross = quantity * side * (raw_exit - raw_entry)
        impact = quantity * IMPACT * (raw_entry + raw_exit)
        fee = quantity * FEE * (entry + exit_price)
        net = trade["pnl"]
        if not (all(map(math.isfinite, (gross, impact, fee))) and
                math.isclose(gross - impact - fee, net, abs_tol=1e-9, rel_tol=1e-12)):
            mismatched += 1
            continue
        gross_moves.append(gross)
        impact_costs.append(impact)
        fee_costs.append(fee)
        nets.append(net)

    amounts = None
    if nets and not (mismatched or unsupported):
        amounts = {"gross_move": math.fsum(gross_moves), "impact_cost": math.fsum(impact_costs),
                   "fees": math.fsum(fee_costs), "net": math.fsum(nets)}
    return {"matched_model_count": len(nets), "unsupported_count": unsupported,
            "mismatch_count": mismatched, "usdt": amounts}


def compare_report(report, start, end):
    """Return a paired comparison for a UTC-inclusive window."""
    start = parse_utc(start) if isinstance(start, str) else start
    end = parse_utc(end) if isinstance(end, str) else end
    if not isinstance(start, datetime) or not isinstance(end, datetime):
        raise ValueError("window bounds must be datetimes or ISO-8601 UTC strings")
    if start.tzinfo is None or end.tzinfo is None or start.utcoffset().total_seconds() != 0 or end.utcoffset().total_seconds() != 0:
        raise ValueError("window bounds must use UTC")
    if start > end:
        raise ValueError("window start must not be after end")
    if not isinstance(report, dict):
        raise ValueError("report must be a JSON object")
    comparison = report.get("timeoutComparison")
    arms = comparison.get("arms") if isinstance(comparison, dict) else None
    if not isinstance(arms, dict) or any(not isinstance(arms.get(name), dict) for name in ARMS):
        raise ValueError("report must contain timeoutComparison arms 10 and 20")

    start_us, end_us = _epoch_microseconds(start), _epoch_microseconds(end)
    rows = {}
    incomplete = {}
    coverage = {}
    for name in ARMS:
        rows[name], incomplete[name], coverage[name] = _arm_rows(arms[name], start_us, end_us)

    ambiguous_keys = {
        key
        for arm_rows in rows.values()
        for key, trades in arm_rows.items()
        if len(trades) > 1
    }
    ambiguous = {
        name: sum(len(rows[name][key]) for key in ambiguous_keys if key in rows[name])
        for name in ARMS
    }
    unique = {
        name: {
            key: trades[0]
            for key, trades in rows[name].items()
            if len(trades) == 1 and key not in ambiguous_keys
        }
        for name in ARMS
    }
    paired_keys = unique["10"].keys() & unique["20"].keys()
    unmatched = {
        name: sum(1 for key in unique[name] if key not in paired_keys)
        for name in ARMS
    }
    if paired_keys:
        net = {
            name: math.fsum(unique[name][key]["pnl"] for key in paired_keys)
            for name in ARMS
        }
        difference = net["20"] - net["10"]
    else:
        net = {"10": None, "20": None}
        difference = None
    coverage_statuses = {arm["status"] for arm in coverage.values()}
    if "ambiguous_truncated_journal" in coverage_statuses:
        coverage_status = "ambiguous_truncated_journal"
    elif "unknown" in coverage_statuses:
        coverage_status = "unknown"
    else:
        coverage_status = "complete"
    if not paired_keys:
        evidence = "insufficient_evidence"
    elif coverage_status == "ambiguous_truncated_journal":
        evidence = "ambiguous_coverage"
    elif coverage_status == "unknown":
        evidence = "coverage_unknown"
    else:
        evidence = "paired"

    return {
        "window": {
            "start": start.isoformat().replace("+00:00", "Z"),
            "end": end.isoformat().replace("+00:00", "Z"),
            "inclusive": True,
        },
        "basis": "Modeled net PnL after fees and impact, before funding",
        "paired_count": len(paired_keys),
        "paired_net_usdt": net,
        "cost_attribution": {
            name: _cost_attribution(unique[name][key] for key in paired_keys)
            for name in ARMS
        },
        "difference_20_minus_10_usdt": difference,
        "unmatched_closed": unmatched,
        "incomplete": incomplete,
        "ambiguous": ambiguous,
        "coverage": {"status": coverage_status, "arms": coverage},
        "evidence": evidence,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="local btc-scalp-paper.json report")
    parser.add_argument("--start", required=True, help="inclusive UTC start, e.g. 2026-12-01T05:23:04Z")
    parser.add_argument("--end", required=True, help="inclusive UTC end, e.g. 2026-12-01T07:16:40Z")
    args = parser.parse_args(argv)
    try:
        with args.report.open(encoding="utf-8") as source:
            report = json.load(source)
        result = compare_report(report, args.start, args.end)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

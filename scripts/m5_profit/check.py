"""M5.11–15. Offline diagnostics only. No account or strategy changes."""
import csv
import hashlib
import io
import sys
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "research"
INVENTORY = ROOT / "paper-inventory-2026-12-30/variants.csv"
EXITS = ROOT / "m5-profit/exits.csv"
INVENTORY_SHA = "518672a6e706be6861432a1c869ba070062f901fa246b1c6acbb3e5332d6720d"
EXITS_SHA = "08aacc011cd93e7a39089e240f2a50c62a2453c836ee959d89a1558cf7c7b507"
WLD = "wld-breakout-forward/baseline"
FOCUS = {"algo-120/V12.61", "algo-240/V12.67", WLD}


def read_csv(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected input: {path.name}")
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))


def number(value):
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("Non-finite measurement")
    return result


def near(value, expected):
    if abs(value - expected) > Decimal("1e-8"):
        raise ValueError(f"Ledger mismatch: {value} vs {expected}")


def stress(row, trades):
    """Fixed fills. Double execution costs, retain signed funding once."""
    if len(trades) != int(row["closed"]) or not trades or row["unit"] != "USDT":
        raise ValueError("Wrong trade population")
    start, end = [datetime.fromisoformat(row[k].replace("Z", "+00:00"))
                  for k in ("start_utc", "data_utc")]
    seen = set()
    values = []
    cost = Decimal(0)
    for trade in trades:
        timestamp = int(trade["exit_ms"])
        if (timestamp in seen or trade["strategy_id"] != row["strategy_id"]
                or not start <= datetime.fromtimestamp(timestamp / 1000, timezone.utc) <= end):
            raise ValueError("Duplicate or misassigned trade")
        seen.add(timestamp)
        keys = ("fees", "slippage") if row["strategy_id"] == WLD else ("entry_fee", "exit_fee")
        fees = [number(trade[key]) for key in keys]
        if min(fees) < 0:
            raise ValueError("Unexpected rebate")
        net = number(trade["net"])
        near(net, number(trade["gross"]) - sum(fees) - number(trade["funding_paid"]))
        values.append(net)
        cost += sum(fees)
    winners = sorted((value for value in values if value > 0), reverse=True)
    losses = -sum(value for value in values if value < 0)
    near(sum(values), number(row["net_closed"]))
    near(sum(values) - sum(winners[:3]), number(row["ex_top3"]))
    if losses:
        near(sum(winners) / losses, number(row["profit_factor"]))
    elif row["profit_factor"]:
        raise ValueError("Undefined profit factor")
    return sum(values) - cost


def evaluate(row, stressed=None):
    """Separate measured failures from unknown tests, never infer external evidence."""
    missing = ["forward_independent", "benchmark", "review"]
    failed = []
    if row["usable"] != "True" or row["evidence"] != "Einzelsumme":
        missing.append("usable_ledger")
    if row["verdict"] == "STOPPEN":
        failed.append("inventory_stop")
    rules = {
        "closed": lambda n: n >= 30 and n == n.to_integral_value(),
        "profit_factor": lambda n: n > Decimal("1.3"),
        "net_closed": lambda n: n > 0,
        "ex_top3": lambda n: n > 0,
        "max_dd_pct": lambda n: 0 <= n < 10,
        "net_double_cost": lambda n: n > 0,
    }
    for key, rule in rules.items():
        value = stressed if key == "net_double_cost" else row[key]
        if value is None or value == "":
            missing.append(key)
        elif not rule(number(value)):
            failed.append(key)
    return {
        "net_double_cost": "" if stressed is None else format(stressed, ".10f"),
        "failed": "|".join(failed),
        "missing": "|".join(missing),
        "result": "NICHT_ERFÜLLT" if failed else "OFFEN",
    }


def report():
    journals = defaultdict(list)
    for item in read_csv(EXITS, EXITS_SHA):
        journals[item["strategy_id"]].append(item)
    if set(journals) != FOCUS:
        raise ValueError("Unexpected journal scope")
    rows = []
    columns = ("strategy_id", "workflow", "start_utc", "data_utc", "unit", "closed",
               "profit_factor", "net_closed", "ex_top3", "max_dd_pct", "verdict")
    for row in read_csv(INVENTORY, INVENTORY_SHA):
        if (row["type"] != "Konto" or row["state"] != "active"
                or row["action"] in {"Nur archivieren", "Nicht anfassen"}):
            continue
        key = row["strategy_id"]
        doubled = stress(row, journals.pop(key)) if key in FOCUS else None
        rows.append({**{k: row[k] for k in columns}, **evaluate(row, doubled)})
    if journals:
        raise ValueError("Unmatched journals")
    return rows


if __name__ == "__main__":
    result = report()
    writer = csv.DictWriter(sys.stdout, fieldnames=list(result[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)

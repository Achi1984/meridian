"""Read-only V2/V3 attribution from Maker V3 worker.log. No exchange access."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def summarize(lines):
    last = None
    cases = {}
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line, parse_float=Decimal)
        v = row["volume"]
        if row["mode"] != "paper" or v["version"] != 3:
            raise ValueError("unexpected worker")
        if last and (row["historicalThrough"] != last["historicalThrough"]
                     or v["start"] != last["volume"]["start"]
                     or v["asof"] < last["volume"]["asof"]):
            raise ValueError("split log at worker restart")
        last = row
        case = v.get("lastClosedBlock")
        if not case or not case["depthFilled"]:
            continue
        if not v["start"] <= case["ts"] <= case["fillTs"] <= case["depthCloseTs"] <= v["asof"]:
            raise ValueError("inconsistent time")
        key = case["ts"], case["symbol"], case["fillTs"]
        if cases.setdefault(key, case) != case:
            raise ValueError("contradictory duplicate")
    if last is None:
        raise ValueError("no worker reports")
    v = last["volume"]
    total = sum((Decimal(c["depthPnl"]) for c in cases.values()), Decimal(0))
    # Every case and the worker aggregate are rounded independently to six places.
    if (len(cases) != v["volBlockedDepthClosed"] or not total.is_finite()
            or abs(total - v["volBlockedDepthPnl"]) > Decimal("0.0000005") * (len(cases)+1)):
        raise ValueError("missing or inconsistent cases: replay required")
    result = dict(asof=v["asof"], tapeLagSeconds=last["tapeLagSeconds"],
                  blockedOrders=v["volBlockedOrders"], openCases=len(v["openBlockedCases"]))
    for label, historical in (("replay", True), ("forward", False)):
        values = [Decimal(c["depthPnl"]) for c in cases.values()
                  if (c["ts"] <= last["historicalThrough"]) == historical]
        result[label] = dict(closed=len(values), avoidedLoss=-sum(min(x,0) for x in values),
                             missedProfit=sum(max(x,0) for x in values), netBenefit=-sum(values))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    with parser.parse_args().log.open(encoding="utf-8") as stream:
        print(json.dumps(summarize(stream), default=float, allow_nan=False))

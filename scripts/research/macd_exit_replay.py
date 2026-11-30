"""Compare MACD exits against completed staged legs from a volume-replay JSON."""
import argparse
import json
from pathlib import Path

from volume_replay import BAR, MINUTE, IMPACT, DAY_FEE, DAY_NOTIONAL, history


def crossings(start, end):
    first = start - 200 * BAR
    bars = history("BTC", "15m", first, end)
    fast = slow = float(bars[first][4])
    signal = previous = 0.0
    result = {}
    for t in range(first, end, BAR):
        price = float(bars[t][4])
        fast += (price-fast)*2/13
        slow += (price-slow)*2/27
        line = fast-slow
        signal += (line-signal)*2/10
        delta = line-signal
        if previous <= 0 < delta or previous >= 0 > delta:
            result[t+BAR] = 1 if delta > 0 else -1
        previous = delta
    return result


def compare(event, signals):
    fills = event["fills"]
    baseline = event["stagedPnl"]
    side = 1 if event["side"] == "long" else -1
    for close, direction in sorted(signals.items()):
        at = close+MINUTE
        if direction == side or close <= event["entryAt"] or at >= fills[-1]["at"]:
            continue
        # Existing staged fills take precedence if the same minute reaches a target.
        retained = [fill for fill in fills if fill["at"] <= at]
        remaining = 1-sum(fill["fraction"] for fill in retained)
        raw = float(history("BTC", "1m", close, at)[close][4])
        exit_price = raw*(1-side*IMPACT)
        entry = event["modeledEntry"]
        net = sum(fill["pnlBeforeFundingUSDT"] for fill in retained)
        net += remaining*DAY_NOTIONAL/entry*(side*(exit_price-entry)-DAY_FEE*(exit_price+entry))
        return dict(baseline=baseline, macd=net, exitAt=at, side=event["side"])
    return dict(baseline=baseline, macd=baseline, exitAt=None, side=event["side"])


def replay(events):
    completed = [e for e in events if e["status"] == "complete"]
    if not completed:
        return []
    start = min(e["signalClose"] for e in completed)
    end = max(e["fills"][-1]["at"] for e in completed)//BAR*BAR
    signals = crossings(start,end)
    return [compare(e,signals) for e in completed]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    events = json.loads(parser.parse_args().report.read_text())["pairs"]
    print(json.dumps(replay(events), allow_nan=False))

"""Independent replay for the three archived BTC/altcoin hypotheses."""
from math import fsum, isclose, isfinite


def verify(btc, bars, rates, trades):
    """Check completeness, timing and cash flows without trusting ledger order."""
    if len(btc) != len(bars) or len(bars) != 60 * 96:
        raise ValueError("unexpected archive length")
    origin = bars[0]["time"]
    for index, (leader, asset) in enumerate(zip(btc, bars)):
        timestamp = origin + index * 900000
        if asset["time"] != timestamp or leader["time"] != timestamp:
            raise ValueError("misaligned candles")
    remaining = {}
    for row in trades:
        key = (row.get("strategy"), row.get("i"))
        if type(key[1]) is not int or key in remaining:
            raise ValueError(f"duplicate or invalid entry {key}")
        remaining[key] = row

    next_entry = {"lag": 100, "runner": 100, "short": 100}
    for i in range(100, len(bars) - 4):
        if i < 4032 <= i + 4:
            continue
        last = bars[i - 1]
        sorted_volume = sorted(b["volume"] for b in bars[i - 97:i - 1])
        reference = (sorted_volume[47] + sorted_volume[48]) / 2
        leader_move = btc[i - 1]["close"] / btc[i - 4]["open"] - 1
        direction = 1 if leader_move > 0 else -1
        move = last["close"] / bars[i - 4]["open"] - 1
        candidates = {}
        if (abs(leader_move) >= .006 and 0 <= direction * move < abs(leader_move) / 2
                and last["volume"] >= reference * .5):
            candidates["lag"] = direction
        if (last["volume"] >= reference * 2 and
                all(last["close"] > b["high"] for b in bars[i - 21:i - 1])):
            candidates["runner"] = 1
        if (last["high"] >= 1.02 * bars[i - 4]["open"]
                and last["close"] < last["open"] and last["close"] <= .995 * last["high"]
                and last["volume"] >= 1.5 * reference):
            candidates["short"] = -1

        for strategy, side in candidates.items():
            if i < next_entry[strategy]:
                continue
            next_entry[strategy] = i + 4
            key = (strategy, i)
            row = remaining.pop(key, None)
            window = "early" if i < 4032 else "late"
            if row is None or row.get("time") != bars[i]["time"] or row.get("window") != window or row.get("side") != side:
                raise ValueError(f"missing or incorrect entry {key}")
            entry = bars[i]["open"]
            exit_value = 1000 * bars[i + 4]["open"] / entry
            gross = side * (exit_value - 1000)
            funding = side * fsum(1000 * b["open"] / entry * rates.get(b["time"], 0)
                                  for b in bars[i + 1:i + 5])
            cost = (1000 + exit_value) * .0007
            expected = dict(cost=cost, gross=gross, funding=funding, net=gross - funding - cost,
                            stress=gross - funding - 2 * cost)
            for field, value in expected.items():
                actual = row.get(field)
                if (type(actual) not in (int, float) or not isfinite(actual)
                        or not isclose(value, actual, rel_tol=1e-12, abs_tol=1e-8)):
                    raise ValueError(f"{field} mismatch {key}")
    if remaining:
        raise ValueError(f"unexpected entry {next(iter(remaining))}")
    return True

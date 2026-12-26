"""M19.58: reconcile long exits against Claude #2609 (on PYTHONPATH).

Each lot is accounted for from entry to its own closing time. Independent
of the strategy logic, which supplies the exit indices and allocation.
"""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m19"))
from ledger import guard

MINUTE = 60_000
PERIOD = 480 * MINUTE
FIELDS = ("gross", "fees", "funding", "net")


def audit(data, r, logs):
    """Raise on a mismatch. Return number of verified journal rows."""
    guard()
    from scripts.m19_reference.reference import settle

    count = 0
    for row in logs:
        signal, entry = int(row["signal"]), int(row["entry"])
        first, end = int(row["first"]), int(row["end"])
        weight = float(row["fraction"])
        guard(signal, entry, signal + MINUTE * first, signal + MINUTE * end)
        lag, remainder = divmod(entry - signal, MINUTE)
        if remainder or signal % MINUTE or not 0 <= lag < first <= end:
            raise ValueError(("execution timing", signal, entry, first, end))
        if weight not in (0.5, 1.0):
            raise ValueError(("allocation", weight))
        _, bars = data[signal]

        def price(j):
            candle = bars[j]
            if candle["time"] != signal + j * MINUTE:
                raise ValueError(("wrong candle", signal, j))
            return float(candle["open"])

        start = price(lag)
        units = float(row["notional"]) / start
        lots = [(first, weight)]
        if weight < 1:
            lots.append((end, 1 - weight))
        last = lots[-1][0]
        events = []
        for j in range(lag, last + 1):
            ts = signal + j * MINUTE
            if ts > entry and ts % PERIOD == 0 and ts not in r:
                raise ValueError(("missing funding", ts))
            if ts in r:
                events.append((ts, price(j), float(r[ts])))
        results = [settle(1, units * share, entry, signal + j * MINUTE,
                          start, price(j), events, float(row["bps"]))
                   for j, share in lots]
        for field, column in zip(FIELDS, zip(*results)):
            expected = math.fsum(column)
            observed = float(row[field])
            if not math.isfinite(expected) or not math.isclose(
                    expected, observed, abs_tol=1e-8, rel_tol=0):
                raise ValueError((count, signal, field, expected, observed))
        count += 1
    if not count:
        raise ValueError("empty journal")
    return count

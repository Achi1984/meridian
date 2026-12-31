"""Offline reference for synthetic 15-minute order-book observations.

The window is [start, end), with UTC-aligned boundaries. Each input names its
intended slot and carries separate exchange and receipt times. Both must be in
that slot and no later than its explicitly supplied lateness limit. A duplicate
invalidates the entire instrument/slot, regardless of arrival order or quality.
Returns compare consecutive valid slot midpoints only; gaps never become zero.
This is not a collector, fill model, or evidence of live availability.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math


STEP = timedelta(minutes=15)
SYMBOLS = ("ALGO", "WLD")


@dataclass(frozen=True)
class Sample:
    symbol: str
    slot: datetime
    observed_at: datetime
    received_at: datetime
    bid: float
    ask: float


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _aligned(value):
    return value.minute % 15 == 0 and value.second == 0 and value.microsecond == 0


def _price(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) and value > 0 else None


def build_grid(start, end, samples, *, max_lateness):
    """Return JSON-compatible rows with gap reasons and adjacent-slot returns."""
    start, end = _utc(start), _utc(end)
    if not _aligned(start) or not _aligned(end) or end <= start:
        raise ValueError("window must have increasing 15-minute UTC boundaries")
    if not isinstance(max_lateness, timedelta) or not timedelta(0) <= max_lateness < STEP:
        raise ValueError("max_lateness must be nonnegative and less than 15 minutes")

    by_slot = {}
    for sample in samples:
        slot = _utc(sample.slot)
        if sample.symbol not in SYMBOLS or not _aligned(slot) or not start <= slot < end:
            raise ValueError("sample must identify a supported instrument and window slot")
        observed_at, received_at = _utc(sample.observed_at), _utc(sample.received_at)
        by_slot.setdefault((sample.symbol, slot), []).append((sample, observed_at, received_at))

    rows = []
    previous = {symbol: None for symbol in SYMBOLS}
    slot = start
    while slot < end:
        for symbol in SYMBOLS:
            candidates = by_slot.get((symbol, slot), [])
            midpoint = None
            if not candidates:
                status = "missing"
            elif len(candidates) != 1:
                status = "duplicate"
            else:
                sample, observed_at, received_at = candidates[0]
                if observed_at < slot or received_at < observed_at:
                    status = "invalid_time"
                elif observed_at > slot + max_lateness or received_at > slot + max_lateness:
                    status = "late"
                else:
                    bid, ask = _price(sample.bid), _price(sample.ask)
                    if bid is None or ask is None or bid > ask:
                        status = "invalid_book"
                    else:
                        status = "ok"
                        midpoint = bid + (ask - bid) / 2
            change = None
            if midpoint is not None and previous[symbol] is not None:
                change = midpoint / previous[symbol] - 1
                if not math.isfinite(change):
                    change = None
            rows.append({
                "slot": slot.isoformat(),
                "symbol": symbol,
                "status": status,
                "midpoint": midpoint,
                "return": change,
            })
            previous[symbol] = midpoint
        slot += STEP
    return rows

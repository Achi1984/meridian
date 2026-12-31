"""Synthetic, offline reference for paired forward-week coverage."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext


START = datetime(2027, 1, 4, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)
WEEK = timedelta(days=7)
SLOTS_PER_WEEK = WEEK // MINUTE
ARMS = ("U", "G")


@dataclass(frozen=True)
class FrozenRules:
    recorded_at: datetime
    u_id: str
    g_id: str


@dataclass(frozen=True)
class Observation:
    at: datetime
    recorded_at: datetime
    rule_id: str
    value: Decimal


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise ValueError("timestamps must be timezone-aware UTC")
    return value


def paired_weeks(rules, observations, as_of):
    """Report every closed week; values are synthetic additive quantities."""
    _utc(as_of)
    if not isinstance(rules, FrozenRules):
        raise ValueError("frozen rules required")
    _utc(rules.recorded_at)
    if rules.recorded_at >= START:
        raise ValueError("rules must be recorded before the forward period")
    rule_ids = {"U": rules.u_id, "G": rules.g_id}
    if any(not isinstance(value, str) or not value.strip() for value in rule_ids.values()):
        raise ValueError("both rule identities are required")
    if not isinstance(observations, dict) or set(observations) != set(ARMS):
        raise ValueError("exactly U and G observations are required")
    if as_of < START:
        raise ValueError("as_of precedes the forward period")

    count = (as_of - START) // WEEK
    end = START + count * WEEK
    buckets = [{"U": [], "G": []} for _ in range(count)]
    for arm in ARMS:
        for item in observations[arm]:
            if not isinstance(item, Observation):
                raise ValueError("invalid observation")
            _utc(item.at)
            _utc(item.recorded_at)
            if not START <= item.at < end:
                raise ValueError("observation outside closed forward weeks")
            if (not isinstance(item.value, Decimal) or not item.value.is_finite()
                    or item.value.as_tuple().exponent < -18
                    or item.value.adjusted() > 17
                    or len(item.value.as_tuple().digits) > 36):
                raise ValueError("values must be bounded finite Decimals")
            buckets[(item.at - START) // WEEK][arm].append(item)

    weeks = []
    for index, bucket in enumerate(buckets):
        start = START + index * WEEK
        expected = {start + i * MINUTE for i in range(SLOTS_PER_WEEK)}
        errors = set()
        times = {}
        for arm in ARMS:
            items = bucket[arm]
            counts = Counter(item.at for item in items)
            times[arm] = set(counts)
            if expected - times[arm]:
                errors.add(f"{arm}:missing")
            if times[arm] - expected:
                errors.add(f"{arm}:shifted")
            if any(n != 1 for n in counts.values()):
                errors.add(f"{arm}:duplicate")
            if any(item.rule_id != rule_ids[arm] for item in items):
                errors.add(f"{arm}:rules")
            if any(not item.at <= item.recorded_at <= as_of for item in items):
                errors.add(f"{arm}:recorded_at")
        if times["U"] != times["G"]:
            errors.add("unpaired")
        result = {
            "start": start,
            "end": start + WEEK,
            "as_of": as_of,
            "rules": rules,
            "complete": not errors,
            "errors": sorted(errors),
            "totals": None,
            "difference_u_minus_g": None,
        }
        if not errors:
            with localcontext() as context:
                context.prec = 50
                totals = {arm: sum((item.value for item in bucket[arm]), Decimal(0))
                          for arm in ARMS}
                result["totals"] = totals
                result["difference_u_minus_g"] = totals["U"] - totals["G"]
        weeks.append(result)
    return weeks

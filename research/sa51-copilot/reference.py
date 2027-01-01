"""Reference minute-coverage accounting for half-open UTC intervals."""

from collections import defaultdict
from collections.abc import Iterable, Mapping

MINUTE_MS = 60_000


def coverage(rows: Iterable[Mapping[str, object]], begin: int, end: int) -> dict:
    """Summarize valid, missing, explicit-gap, and conflicting UTC minutes.

    Timestamps are Unix epoch milliseconds aligned to whole UTC minutes. Each
    row has an integer ``ms`` timestamp and a boolean ``valid`` status. The
    interval includes ``begin`` and excludes ``end``.
    """
    if any(type(value) is not int or value % MINUTE_MS for value in (begin, end)):
        raise ValueError("window must use whole UTC minutes")
    if begin >= end:
        raise ValueError("window must be non-empty")

    statuses = defaultdict(set)
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("row must be a mapping")
        timestamp = row.get("ms")
        valid = row.get("valid")
        if type(timestamp) is not int or timestamp % MINUTE_MS:
            raise ValueError("row timestamp must use a whole UTC minute")
        if type(valid) is not bool:
            raise ValueError("row status must be boolean")
        if begin <= timestamp < end:
            statuses[timestamp].add(valid)

    valid_minutes = []
    missing_minutes = []
    explicit_gap_minutes = []
    conflicting_minutes = []
    for timestamp in range(begin, end, MINUTE_MS):
        state = statuses.get(timestamp)
        if state is None:
            missing_minutes.append(timestamp)
        elif len(state) > 1:
            conflicting_minutes.append(timestamp)
        elif True in state:
            valid_minutes.append(timestamp)
        else:
            explicit_gap_minutes.append(timestamp)

    unavailable = set(missing_minutes + explicit_gap_minutes + conflicting_minutes)
    gaps = []
    gap_start = None
    for timestamp in range(begin, end + MINUTE_MS, MINUTE_MS):
        if timestamp < end and timestamp in unavailable:
            if gap_start is None:
                gap_start = timestamp
        elif gap_start is not None:
            gaps.append({
                "start": gap_start,
                "end": timestamp,
                "minutes": (timestamp - gap_start) // MINUTE_MS,
            })
            gap_start = None

    longest_gap = None
    for gap in gaps:
        if longest_gap is None or gap["minutes"] > longest_gap["minutes"]:
            longest_gap = gap

    return {
        "expected": (end - begin) // MINUTE_MS,
        "valid_minutes": valid_minutes,
        "missing_minutes": missing_minutes,
        "explicit_gap_minutes": explicit_gap_minutes,
        "conflicting_minutes": conflicting_minutes,
        "gaps": gaps,
        "longest_gap": longest_gap,
    }

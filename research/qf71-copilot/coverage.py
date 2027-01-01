"""Synthetic, offline reference for per-stream UTC minute coverage."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


STREAMS = (
    "ALGO.mark",
    "ALGO.book",
    "WLD.mark",
    "WLD.book",
    "paper.arm1",
    "paper.arm2",
    "paper.arm3",
)
MINUTE = timedelta(minutes=1)


@dataclass(frozen=True)
class Observation:
    stream: str
    observed_at: datetime
    run: str
    valid: bool


def _utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _minute(value):
    return value.replace(second=0, microsecond=0)


def coverage(observations, start, end):
    """Return every slot in [start, end), retaining the first observation per stream."""
    start, end = _utc(start), _utc(end)
    if start != _minute(start) or end != _minute(end) or start >= end:
        raise ValueError("bounds must be increasing UTC minute boundaries")

    selected = {}
    duplicates = {stream: 0 for stream in STREAMS}
    for observation in observations:
        if not isinstance(observation, Observation):
            raise ValueError("expected Observation")
        if observation.stream not in STREAMS:
            raise ValueError("unknown stream")
        if not isinstance(observation.run, str) or not observation.run:
            raise ValueError("run must be a nonempty string")
        if type(observation.valid) is not bool:
            raise ValueError("valid must be a boolean")
        timestamp = _utc(observation.observed_at)
        minute = _minute(timestamp)
        if not start <= minute < end:
            continue
        key = (minute, observation.stream)
        if key in selected:
            duplicates[observation.stream] += 1
            if timestamp >= _utc(selected[key].observed_at):
                continue
        selected[key] = observation

    totals = {
        stream: {"valid": 0, "invalid": 0, "missing": 0, "duplicates": duplicates[stream]}
        for stream in STREAMS
    }
    slots = []
    minute = start
    paired = 0
    while minute < end:
        streams = {}
        for stream in STREAMS:
            observation = selected.get((minute, stream))
            state = "missing" if observation is None else "valid" if observation.valid else "invalid"
            totals[stream][state] += 1
            streams[stream] = {
                "state": state,
                "observed_at": None if observation is None else _utc(observation.observed_at),
                "run": None if observation is None else observation.run,
            }
        is_paired = all(item["state"] == "valid" for item in streams.values())
        paired += is_paired
        slots.append({"minute": minute, "streams": streams, "paired": is_paired})
        minute += MINUTE
    return {"expected": len(slots), "paired": paired, "streams": totals, "slots": slots}

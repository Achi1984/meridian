"""Synthetic, offline reference for provisional exit warnings; not a journal parser.

All times are integer milliseconds. A journal's ``through`` is an explicit
inclusive witness that the exact position still existed at that model time,
not the time at which a file was read. An exit bar is its start, not a fill.
Only the earliest started sample per arm and minute is used, even if it is a
gap. Evidence exactly at the end of the bar is not evidence *beyond* it.
"""
from dataclasses import dataclass

MINUTE = 60_000
STEPS = {"ALGO-120": 15 * MINUTE, "ALGO-240": 15 * MINUTE, "WLD": 30 * MINUTE}


@dataclass(frozen=True)
class Position:
    arm: str
    start: int
    side: int
    entry: float
    qty: float


@dataclass(frozen=True)
class Warning:
    bar: int
    position: Position
    reason: str


@dataclass(frozen=True)
class Observation:
    slot: int
    started: int
    source: str
    received: int
    arm: str
    warnings: tuple = ()
    gap: bool = False


@dataclass(frozen=True)
class Journal:
    position: Position
    recorded_at: int
    through: int | None = None
    exit_bar: int | None = None
    reason: str | None = None
    exit_reported_at: int | None = None


def audit(observations, journals):
    """Return one decision per first warning and explicit duplicate counts."""
    selected = {}
    duplicates = 0
    for row in observations:
        if (row.arm not in STEPS or type(row.slot) is not int or row.slot % MINUTE
                or type(row.started) is not int or type(row.received) is not int
                or not row.slot <= row.started <= row.received < row.slot + MINUTE
                or not row.source or row.gap and row.warnings):
            raise ValueError("invalid observation")
        key = (row.arm, row.slot)
        previous = selected.get(key)
        if previous is not None:
            duplicates += 1
            if (previous.started, previous.source) == (row.started, row.source):
                if previous != row:
                    raise ValueError("conflicting duplicate")
                continue
            if (previous.started, previous.source) < (row.started, row.source):
                continue
        selected[key] = row

    book = {}
    for record in journals:
        p = record.position
        if (p.arm not in STEPS or p.side not in (-1, 1) or p.qty <= 0 or p.entry <= 0
                or type(p.start) is not int or type(record.recorded_at) is not int
                or record.recorded_at < p.start
                or record.through is not None and
                (type(record.through) is not int or not p.start <= record.through <= record.recorded_at)
                or record.exit_bar is not None and
                (type(record.exit_bar) is not int or record.exit_bar % STEPS[p.arm]
                 or not p.start <= record.exit_bar <= record.recorded_at or not record.reason
                 or p.arm == "WLD" and record.recorded_at < record.exit_bar + STEPS[p.arm]
                 or record.through is not None and record.through >= record.exit_bar)
                or record.exit_bar is None and (record.reason is not None or record.exit_reported_at is not None)
                or record.exit_reported_at is not None and
                (type(record.exit_reported_at) is not int
                 or not record.exit_bar <= record.exit_reported_at <= record.recorded_at
                 or p.arm == "WLD" and record.exit_reported_at < record.exit_bar + STEPS[p.arm])):
            raise ValueError("invalid journal evidence")
        identity = (p.arm, p.start)
        if identity in book:
            raise ValueError("ambiguous journal position")
        book[identity] = record

    first = {}
    repeats = 0
    for (arm, slot), row in sorted(selected.items(), key=lambda item: (item[0][1], item[0][0])):
        seen = set()
        for warning in row.warnings:
            p = warning.position
            if (p.arm != arm or p.side not in (-1, 1) or p.entry <= 0 or p.qty <= 0
                    or type(p.start) is not int or type(warning.bar) is not int
                    or warning.bar % STEPS[arm] or not p.start <= warning.bar <= slot
                    or not warning.reason):
                raise ValueError("invalid warning")
            key = (arm, warning.bar, p.side)
            if key in seen:
                raise ValueError("ambiguous warning")
            seen.add(key)
            if key in first:
                if first[key][0].position != p:
                    raise ValueError("conflicting warning position")
                repeats += 1
                continue
            first[key] = (warning, row)

    decisions = []
    for warning, row in first.values():
        p = warning.position
        record = book.get((p.arm, p.start))
        missing = [slot for slot in range(warning.bar, row.slot + MINUTE, MINUTE)
                   if (p.arm, slot) not in selected or selected[p.arm, slot].gap]
        receipt = None
        if (record and record.position == p and record.exit_bar == warning.bar
                and record.exit_reported_at is not None):
            receipt = "after_warning" if record.exit_reported_at > row.received else "before_or_equal"
        if missing:
            status = "gap_before_warning"
        elif record is None or record.position != p:
            status = "open"
        elif record.exit_bar is not None and record.exit_bar < warning.bar:
            status = "warning_after_exit"
        elif record.exit_bar == warning.bar:
            status = "confirmed" if record.reason == warning.reason else "reason_changed"
        elif record.through is not None and record.through > warning.bar + STEPS[p.arm]:
            status = "false_alarm"
        else:
            status = "open"
        decisions.append(dict(arm=p.arm, bar=warning.bar, side=p.side,
                              first_received=row.received, reason=warning.reason,
                              status=status, receipt=receipt, missing=missing))
    return dict(decisions=decisions, duplicate_rows=duplicates, repeat_warnings=repeats)

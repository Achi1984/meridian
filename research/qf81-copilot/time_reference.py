"""Synthetic timing evidence only; no strategy decisions or fills."""

from dataclasses import dataclass


MINUTE = 60_000
PAPER_MAX_AGE = 5 * MINUTE
CHECKPOINTS = (120, 240, 30)


@dataclass(frozen=True)
class Sample:
    minute: int
    mark_at: int
    paper_at: int
    published_at: int
    model_at: int


def assess(samples, start, checkpoint, candle_close, confirmation_at, decision_at):
    """Assess a continuous synthetic timeline, without inventing missing events."""
    if checkpoint not in CHECKPOINTS or type(start) is not int or start % MINUTE:
        raise ValueError("invalid checkpoint or start")
    if any(type(t) is not int for t in (confirmation_at, decision_at)):
        raise ValueError("invalid event time")

    boundary = start + checkpoint * MINUTE
    if type(candle_close) is not int or candle_close != boundary:
        return False
    expected = start
    for row in samples:
        if not isinstance(row, Sample) or any(
            type(t) is not int for t in (
                row.minute, row.mark_at, row.paper_at, row.published_at, row.model_at
            )
        ):
            raise ValueError("invalid sample")
        if row.minute != expected or row.minute > boundary:
            return False
        if not (row.minute <= row.mark_at <= row.model_at
                and row.minute <= row.model_at < row.minute + MINUTE):
            return False
        if not (row.paper_at <= row.published_at <= row.model_at
                and 0 <= row.model_at - row.paper_at <= PAPER_MAX_AGE):
            return False
        expected += MINUTE

    return (expected == boundary + MINUTE
            and boundary <= confirmation_at <= decision_at
            and boundary <= decision_at < boundary + MINUTE
            and decision_at >= row.model_at)

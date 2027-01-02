"""Offline concentration metrics for repeated dates."""

from collections import Counter


def concentration(dates):
    counts = Counter(dates)
    if not counts:
        return (0, 0, 0)

    total = sum(counts.values())
    return (
        len(counts),
        max(counts.values()) / total,
        total * total / sum(count * count for count in counts.values()),
    )

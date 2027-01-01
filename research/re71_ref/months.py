from datetime import date
from math import isfinite
from statistics import median


def group(rows):
    starts = set()
    values_by_month = {}

    for start, excess_return in rows:
        if (
            not isinstance(start, str)
            or len(start) != 7
            or start[4] != "-"
            or not start[:4].isdigit()
            or not start[5:].isdigit()
        ):
            raise ValueError("start month must use YYYY-MM format")
        try:
            date.fromisoformat(f"{start}-01")
        except ValueError as error:
            raise ValueError("start month must be a valid YYYY-MM date") from error

        if start in starts:
            raise ValueError(f"duplicate start month: {start}")
        starts.add(start)

        if not isfinite(excess_return):
            raise ValueError("excess return must be finite")
        values_by_month.setdefault(int(start[5:]), []).append(excess_return)

    return {
        month: (
            len(values),
            sum(value > 0 for value in values),
            median(values),
        )
        for month, values in sorted(values_by_month.items())
    }

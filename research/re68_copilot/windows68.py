from bisect import bisect_left


def windows(dates, equity):
    """Return rolling 12-month returns for sorted dates with complete edge months.

    Equity contains end-of-day values; the initial capital before the first day
    is 1000. Each window uses the equity immediately before its first month.
    """
    if len(dates) != len(equity):
        raise ValueError("dates and equity must have the same length")
    if not dates:
        return []

    months = [date.year * 12 + date.month - 1 for date in dates]
    result = []
    for start in range(months[0], months[-1] - 10):
        first = bisect_left(months, start)
        end = bisect_left(months, start + 12)
        opening = equity[first - 1] if first else 1000
        closing = equity[end - 1] if end else 1000
        start_year, start_month = divmod(start, 12)
        end_year, end_month = divmod(start + 11, 12)
        result.append((
            f"{start_year:04d}-{start_month + 1:02d}",
            f"{end_year:04d}-{end_month + 1:02d}",
            closing / opening - 1,
        ))
    return result

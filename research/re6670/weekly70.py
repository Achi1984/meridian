"""Remove the largest positive ISO-week P&L contributions from net P&L."""


def adjusted(dates, equity):
    """Return net USD less up to five positive weekly USD contributions.

    Equity contains end-of-day values after costs, starting from 1000 USD
    before the first date. No external cash flows are assumed.
    """
    if len(dates) != len(equity):
        raise ValueError("dates and equity must have equal lengths")

    weeks = {}
    previous_date = None
    previous_equity = 1000
    for day, close in zip(dates, equity):
        if previous_date is not None and day <= previous_date:
            raise ValueError("dates must be strictly increasing")
        iso = day.isocalendar()
        week = (iso.year, iso.week)
        weeks[week] = weeks.get(week, 0) + close - previous_equity
        previous_date = day
        previous_equity = close

    positive = sorted((value for value in weeks.values() if value > 0), reverse=True)
    return previous_equity - 1000 - sum(positive[:5])


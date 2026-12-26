"""M17.03. Frozen, rolling 24/6 calendar-month walk-forward on daily returns.

Supply one row per UTC calendar day, starting on a month boundary. Each row:
{"day": "2023-01-01", "signal_day": "2022-12-31", "series": {
    "rule": {"gross": .001, "fees": .0001, "slippage": .0002, "funding": -.0001},
    "hold": {"gross": .0005, "fees": 0, "slippage": 0, "funding": 0}}}

All figures are fractions of opening equity. Positive funding is a cost and
negative funding a credit. All series, even the benchmark, need explicit
costs. Supply precommitted returns of independently executable daily books
(including transition costs); do not splice unpriced open positions. This
checks declared timing, not whether upstream prices or signals were honest.
Run disjoint test windows once. Older windows may enter subsequent training.
No sealed-data claim, brokerage interface, or persistent release state.
"""
from datetime import date, timedelta
from math import isfinite

DAY = timedelta(days=1)


def _date(value):
    if not isinstance(value, str):
        raise ValueError("ISO date required")
    dt = date.fromisoformat(value)
    if value != dt.isoformat() or dt.year >= 2027:
        raise ValueError("date outside historical scope")
    return dt


def _month(start, offset):
    year, month = divmod(start.month - 1 + offset, 12)
    return date(start.year + year, month + 1, 1)


def _net(row):
    fields = ("gross", "fees", "slippage", "funding")
    if not isinstance(row, dict) or set(row) != set(fields):
        raise ValueError("missing or unexpected cost/return field")
    if not all(type(v) in (float, int) and isfinite(v) for v in row.values()):
        raise ValueError("invalid daily value")
    gross, fees, slip, funding = (row[k] for k in fields)
    if fees < 0 or slip < 0:
        raise ValueError("negative fees or slippage")
    net = gross - fees - slip - funding
    if not isfinite(net) or net <= -1:
        raise ValueError("invalid return or insolvency: stop evaluation")
    return net


def _performance(rows, key):
    equity = peak = 1.0
    worst = 0.0
    for daily in rows:
        equity *= 1 + daily[key]
        if not isfinite(equity) or equity <= 0:
            raise ValueError("invalid equity path")
        peak = max(peak, equity)
        worst = max(worst, 1 - equity / peak)
    return equity - 1, worst


def walk_forward(rows, variants, benchmark="hold"):
    """Select by training net, tie-break by name, never consult test for selection.

    Pass a fixed list/tuple of strategy names. All rows must contain exactly
    those series and the benchmark. Output uses half-open UTC dates, fractions
    and positive drawdown magnitudes measured from a fresh 1 in every window.
    Reject incomplete coverage instead of quietly dropping poor trailing days.
    """
    if not isinstance(variants, (tuple, list)) or not variants:
        raise ValueError("fixed variants required")
    variants = tuple(variants)
    names = (*variants, benchmark)
    if (not all(isinstance(s, str) and s.strip() == s and s for s in names)
            or len(set(names)) != len(names)):
        raise ValueError("invalid or duplicate identifier")
    expected_names = set(names)
    train, test, output = [], [], []
    expected = None
    for record in rows:
        if not isinstance(record, dict):
            raise ValueError("daily object required")
        day = _date(record.get("day"))
        if expected is None:
            if day.day != 1:
                raise ValueError("start on first of month")
            train_start = day
            start = _month(train_start, 24)
            end = _month(start, 6)
        elif day != expected:
            raise ValueError("missing, duplicate or unordered day")
        if _date(record.get("signal_day")) != day - DAY:
            raise ValueError("require signal from preceding day")
        if day == start:
            # Freeze before accessing even the first day's test returns.
            scores = {v: _performance(train, v)[0] for v in variants}
            winner = min(scores, key=lambda v: (-scores[v], v))
        series = record.get("series")
        if not isinstance(series, dict) or set(series) != expected_names:
            raise ValueError("inconsistent universe")
        current = {name: _net(series[name]) for name in names}
        expected = day + DAY
        if day < start:
            train.append(current)
            continue
        test.append(current)
        if expected == end:
            net, dd = _performance(test, winner)
            hold, hold_dd = _performance(test, benchmark)
            output.append(dict(train_start=train_start.isoformat(), start=start.isoformat(),
                               end=end.isoformat(), selected=winner, train_net=scores[winner],
                               days=len(test), net=net, dd=dd, benchmark=hold,
                               benchmark_dd=hold_dd, benchmark_id=benchmark))
            next_train = _month(train_start, 6)
            train = train[(next_train-train_start).days:] + test
            test = []
            train_start, start, end = next_train, end, _month(end, 6)
    if test or not output:
        raise ValueError("need 24 training months plus complete six-month tests")
    return output

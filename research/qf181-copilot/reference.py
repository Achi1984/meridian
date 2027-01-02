"""Synthetic offline journal countercalculation, with weeks starting Monday UTC."""
from datetime import datetime, timedelta, timezone
from fractions import Fraction


FORWARD = datetime(2027, 1, 1, tzinfo=timezone.utc)


def number(value):
    if isinstance(value, bool):
        raise ValueError('invalid number')
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError, TypeError) as exc:
        raise ValueError('invalid number') from exc


def utc(value):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('timezone-aware datetime required')
    return value.astimezone(timezone.utc)


def week(value):
    day = utc(value).date()
    return day - timedelta(days=day.weekday())


def calculate(entry, exit_at, requested, reserved, lot, journal_notional, journal_net):
    """Scale the original journal net, including its costs and funding, by missing nominal."""
    entry = utc(entry)
    exit_at = None if exit_at is None else utc(exit_at)
    requested, reserved, lot, journal_notional = map(
        number, (requested, reserved, lot, journal_notional))
    if (lot <= 0 or journal_notional <= 0 or not 0 <= reserved <= requested <= journal_notional
            or exit_at is not None and exit_at <= entry):
        raise ValueError('invalid position')
    if (exit_at is None) != (journal_net is None):
        raise ValueError('open position or journal net inconsistent')
    requested_contracts = requested // lot
    reserved_contracts = reserved // lot
    missing = requested_contracts - reserved_contracts
    net = None if journal_net is None else number(journal_net) * missing * lot / journal_notional
    delta = None if net is None else -net
    return dict(entry=entry, exit_at=exit_at, phase='forward' if entry >= FORWARD else 'technical',
                week=week(entry), requested_contracts=requested_contracts,
                reserved_contracts=reserved_contracts, missing_contracts=missing,
                missing_net=net, delta=delta,
                loss_avoided=None if delta is None else max(Fraction(0), delta),
                missed_profit=None if delta is None else max(Fraction(0), -delta),
                carryover=None if exit_at is None else week(exit_at) != week(entry))


def weekly(cases):
    """Group by entry week; carryovers are a subset, and open carryovers are unknown."""
    groups = {}
    for case in cases:
        key = case['phase'], case['week']
        groups.setdefault(key, []).append(case)
    result = {}
    for key, rows in groups.items():
        known = [row for row in rows if row['delta'] is not None]
        complete = len(known) == len(rows)
        sums = {field: sum((row[field] for row in known), Fraction(0))
                for field in ('delta', 'loss_avoided', 'missed_profit')}
        carryovers = [row for row in known if row['carryover']]
        carryover_sums = {field: sum((row[field] for row in carryovers), Fraction(0))
                          for field in sums}
        result[key] = dict(cases=len(rows), open=len(rows) - len(known),
                           carryovers=len(carryovers), carryover_known=carryover_sums,
                           known=sums,
                           total=sums.copy() if complete else None)
    return result

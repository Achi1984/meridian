"""ECO69. Reconcile one synthetic order against an independent final journal.

The caller associates both sources with the order and verifies finality. This
checks record equality and reconstructs the totals without using ledger code.
Amounts are integer micro-USDT. Each lot represents ten units.
"""
from fractions import Fraction
from math import ceil


def _check(valid, reason):
    if not valid:
        raise ValueError(reason)


def _natural(value, least=1):
    return type(value) is int and value >= least


def _rebuild(source, limit, max_bp, planned):
    _check(type(source) is list, "expected list of executions")
    ids = set()
    filled = value = fees = 0
    for index, row in enumerate(source, 1):
        _check(type(row) is list and len(row) == 5, "invalid execution row")
        seq, exec_id, ticks, lots, bp = row
        _check(all(_natural(x) for x in row[:4]), "invalid execution integer")
        _check(_natural(bp, 0) and bp <= max_bp, "invalid fee rate")
        _check(index == seq, "missing or out-of-order execution")
        _check(exec_id not in ids, "repeated execution")
        ids.add(exec_id)
        _check(ticks <= limit, "price exceeds limit")
        filled += lots
        _check(filled <= planned, "quantity exceeds reservation")
        per_lot = ticks * 100
        value += per_lot * lots
        fees += ceil(Fraction(per_lot * bp, 10_000)) * lots
    return len(source), filled, value, fees


def verify(limit, max_bp, planned, fills, terminal, journal):
    """Return (count, filled, value, fees) or reject the entire order."""
    _check(_natural(limit) and _natural(planned), "invalid order terms")
    _check(_natural(max_bp, 0) and max_bp <= 10_000, "invalid fee ceiling")
    _check(type(terminal) is list and len(terminal) == 4
           and all(_natural(v, 0) for v in terminal), "invalid terminal totals")
    observed = _rebuild(fills, limit, max_bp, planned)
    external = _rebuild(journal, limit, max_bp, planned)
    _check(fills == journal and observed == external, "journal mismatch")
    _check(external == tuple(terminal), "terminal mismatch")
    return external

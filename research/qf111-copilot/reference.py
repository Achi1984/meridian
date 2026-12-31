"""Synthetic, offline exit comparison; book prices are indications, not fills.

The common entry price is already depth-adjusted. Exit prices are obtained
directly from the book, so neither leg receives another slippage charge.
"""
from decimal import Decimal


def number(value, *, zero=False):
    if type(value) not in (int, float, str, Decimal):
        raise ValueError('invalid number')
    try:
        result = Decimal(str(value))
    except ArithmeticError as exc:
        raise ValueError('invalid number') from exc
    if not result.is_finite() or result < 0 or (not zero and result == 0):
        raise ValueError('invalid number')
    return result


def levels(book, side):
    try:
        rows = book[side]
        if len(rows) != 20:
            raise ValueError('incomplete depth')
        result = []
        for price, quantity in rows:
            price = number(price)
            quantity = number(quantity)
            if quantity != quantity.to_integral_value():
                raise ValueError('fractional contracts')
            if result and (price <= result[-1][0] if side == 'asks'
                           else price >= result[-1][0]):
                raise ValueError('unordered depth')
            result.append((price, int(quantity)))
        return result
    except (KeyError, TypeError, ArithmeticError) as exc:
        raise ValueError('invalid book') from exc


def exit_value(book, side, contracts, unit):
    asks, bids = levels(book, 'asks'), levels(book, 'bids')
    if bids[0][0] >= asks[0][0]:
        raise ValueError('crossed book')
    remaining = contracts
    gross = Decimal(0)
    for price, available in bids if side == 1 else asks:
        count = min(remaining, available)
        gross += price * count * unit
        remaining -= count
        if not remaining:
            return gross
    raise ValueError('insufficient depth')


def compare(side, reservation, entry_reference, entry_execution, unit, fee_rate,
            early_book, late_book):
    """Return both net outcomes and early minus late, for the same entry.

    Reservation sizes whole contracts at entry_reference. entry_execution is
    the common, already depth-adjusted entry price per underlying unit; fees
    apply once to each entry/exit notional. Funding and any other common
    charges are outside this isolated synthetic comparison.
    """
    if type(side) is not int or side not in (-1, 1):
        raise ValueError('invalid side')
    if type(unit) is not int or unit <= 0:
        raise ValueError('invalid contract unit')
    reservation = number(reservation)
    entry_reference = number(entry_reference)
    entry_execution = number(entry_execution)
    fee_rate = number(fee_rate, zero=True)
    if fee_rate > 1:
        raise ValueError('invalid fee')
    contracts = int(reservation // (entry_reference * unit))
    if not contracts:
        raise ValueError('below one contract')
    entry_gross = entry_execution * unit * contracts
    if entry_gross > reservation:
        raise ValueError('entry exceeds reservation')
    early_gross = exit_value(early_book, side, contracts, unit)
    late_gross = exit_value(late_book, side, contracts, unit)

    def net(exit_gross):
        return side * (exit_gross - entry_gross) - fee_rate * (entry_gross + exit_gross)

    early, late = net(early_gross), net(late_gross)
    return dict(contracts=contracts, early_gross=early_gross, late_gross=late_gross,
                early_net=early, late_net=late, difference=early - late)

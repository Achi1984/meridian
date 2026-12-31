"""Synthetic exit cash-flow reference; not evidence of executable fills."""
from fractions import Fraction


SPECS = {
    'ALGO-120': (10, Fraction(7, 10000)),
    'ALGO-240': (10, Fraction(7, 10000)),
    'WLD': (1, Fraction(8, 10000)),
}


def close(arm, side, contracts, bids, asks):
    """Price whole contracts individually, or block the entire quote.

    Fees apply to gross notional; closing a short is a negative cash flow.
    Inputs are synthetic levels, not validated exchange-book evidence.
    """
    if (arm not in SPECS or type(side) is not int or side not in (1, -1)
            or type(contracts) is not int or contracts <= 0):
        raise ValueError('invalid synthetic position')
    unit, rate = SPECS[arm]
    levels = bids if side == 1 else asks
    prices = []
    for price, size in levels:
        if type(size) is not int or size <= 0 or Fraction(str(price)) <= 0:
            raise ValueError('invalid synthetic level')
        prices.extend([Fraction(str(price))] * min(size, contracts))
        if len(prices) >= contracts:
            break
    if len(prices) < contracts:
        return {'status': 'insufficient_depth', 'missing_contracts': contracts - len(prices)}
    gross = sum(prices[:contracts]) * unit
    fee = gross * rate
    return {
        'status': 'quoted',
        'notional': gross,
        'vwap': gross / (contracts * unit),
        'fee': fee,
        'net': side * gross - fee,
    }

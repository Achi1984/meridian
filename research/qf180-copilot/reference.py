"""Independent arithmetic for an already verified full-size exit pair."""
from decimal import Decimal, InvalidOperation


def _amount(value):
    if isinstance(value, bool):
        raise ValueError('invalid amount')
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError('invalid amount') from None
    if not amount.is_finite() or amount < 0:
        raise ValueError('invalid amount')
    return amount


def compare(*, selection, pair_status, source_verified, reserved_contracts,
            entry_contracts, side, entry_notional, entry_fee, early, late):
    """Return no metrics unless the complete, source-verified pair is eligible."""
    if selection != 'first':
        return {'status': 'not_first'}
    if type(reserved_contracts) is not int or reserved_contracts <= 0:
        return {'status': 'no_reservation'}
    if pair_status != 'paired' or source_verified is not True:
        return {'status': 'unverified_pair'}
    if not isinstance(early, dict) or not isinstance(late, dict):
        return {'status': 'missing_pair'}
    if (type(entry_contracts) is not int or entry_contracts != reserved_contracts
            or any(type(leg.get('contracts')) is not int
                   or leg['contracts'] != reserved_contracts for leg in (early, late))):
        return {'status': 'incomplete_size'}
    if (type(early.get('request')) is not int or type(late.get('request')) is not int
            or not 0 <= early['request'] < late['request']):
        return {'status': 'unverified_pair'}
    if type(side) is not int or side not in (-1, 1):
        raise ValueError('invalid side')
    try:
        entry = _amount(entry_notional)
        fee = _amount(entry_fee)
        if not entry:
            raise ValueError('invalid entry notional')
        nets = [side * (_amount(leg['notional']) - entry) - fee - _amount(leg['fee'])
                for leg in (early, late)]
    except KeyError:
        return {'status': 'missing_pair'}
    a, b = nets
    early_loss, late_loss = max(-a, Decimal(0)), max(-b, Decimal(0))
    early_gain, late_gain = max(a, Decimal(0)), max(b, Decimal(0))
    return {
        'status': 'paired',
        'early_net': a,
        'late_net': b,
        'early_minus_late': a - b,
        'loss_avoided': max(Decimal(0), late_loss - early_loss),
        'additional_loss': max(Decimal(0), early_loss - late_loss),
        'missed_profit': max(Decimal(0), late_gain - early_gain),
        'secured_profit': max(Decimal(0), early_gain - late_gain),
    }

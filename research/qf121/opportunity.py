"""Fixed counterfactual exit comparisons. Indicative quotes, before funding."""
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf111'))
from quotes import MIN, SPEC, compare_quotes


def _empty(status):
    return dict(status=status, early={}, late={}, net_delta=None,
                early_net=None, late_net=None, late_minus_early=None,
                missed_profit=None, loss_avoided=None)


def evaluate(books, trade, nominal, early, until):
    """Use one rounded reservation and the same fee-bearing model entry throughout.

    'until' excludes the cutoff millisecond. Each endpoint needs a complete
    observation window, even if a candidate quote is already available.
    """
    arm, side = trade['arm'], trade['side']
    journal = trade.get('exit_known')
    if (type(early) is not int or type(until) is not int or early < 0 or until < 0
            or journal is not None and (type(journal) is not int or journal < 0)
            or type(side) is not int or side not in (-1, 1)
            or arm not in SPEC or arm != 'WLD' and side != 1):
        raise ValueError('invalid comparison inputs')
    _, unit, fee = SPEC[arm]
    lot = Decimal(str(trade['entry'])) * unit
    size = Decimal(str(nominal))
    if not lot.is_finite() or lot <= 0 or not size.is_finite() or size < 0:
        raise ValueError('invalid entry or reservation')
    contracts = int(size // lot)
    cost = contracts * lot * (side + fee)
    targets = {'journal': journal}
    targets.update({f'{m}m': early + m * MIN for m in (15, 30, 60)})
    result = {}
    for label, late in targets.items():
        modes = result[label] = {}
        pairs = None
        for mode in ('strict', 'diagnostic'):
            row = modes[mode] = _empty('pending')
            if not contracts:
                row['status'] = 'no_reserved_lot'
                continue
            if early >= until or late is None or late >= until:
                continue
            if late <= early:
                row['status'] = 'not_early'
                continue
            end = (late // MIN + 1) * MIN if mode == 'strict' else late + MIN + 1
            if end > until:
                continue
            if pairs is None:
                pairs = compare_quotes(books, arm, side, contracts, early, late)
            row.update(pairs[mode])
            if row['status'] != 'paired':
                continue
            a, b = (Decimal(str(row[k]['net'])) - cost for k in ('early', 'late'))
            row.update(early_net=float(a), late_net=float(b),
                       late_minus_early=float(b - a),
                       missed_profit=float(max(0, b - max(0, a))),
                       loss_avoided=float(max(0, -b - max(0, -a))))
    return result

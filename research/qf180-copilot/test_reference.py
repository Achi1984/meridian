import unittest
from decimal import Decimal
from pathlib import Path
import sys

from reference import compare

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf121'))
from opportunity import MIN, evaluate


def inputs():
    return dict(selection='first', pair_status='paired', source_verified=True,
                reserved_contracts=2, entry_contracts=2, side=1,
                entry_notional='200', entry_fee='1',
                early=dict(contracts=2, notional='191', fee='1', request=1),
                late=dict(contracts=2, notional='181', fee='1', request=2))


class ReferenceTests(unittest.TestCase):
    def test_loss_gain_and_zero_crossing(self):
        cases = [
            ('191', '181', '-11', '-21', '10', '0', '0', '0'),
            ('181', '191', '-21', '-11', '0', '10', '0', '0'),
            ('211', '221', '9', '19', '0', '0', '10', '0'),
            ('221', '211', '19', '9', '0', '0', '0', '10'),
            ('191', '211', '-11', '9', '0', '11', '9', '0'),
            ('211', '191', '9', '-11', '11', '0', '0', '9'),
            ('202', '202', '0', '0', '0', '0', '0', '0'),
            ('202', '191', '0', '-11', '11', '0', '0', '0'),
        ]
        for early, late, a, b, avoided, extra, missed, secured in cases:
            with self.subTest(early=early, late=late):
                data = inputs()
                data['early']['notional'], data['late']['notional'] = early, late
                result = compare(**data)
                expected = list(map(Decimal, (a, b, avoided, extra, missed, secured)))
                self.assertEqual([result[k] for k in ('early_net', 'late_net',
                    'loss_avoided', 'additional_loss', 'missed_profit', 'secured_profit')],
                    expected)
                self.assertEqual(result['early_minus_late'], expected[0] - expected[1])
                self.assertEqual(result['early_minus_late'],
                                 expected[2] - expected[3] - expected[4] + expected[5])

    def test_short_fee_bearing_cashflows(self):
        data = inputs()
        data.update(side=-1, entry_fee='0.16',
                    early=dict(contracts=2, notional='190', fee='0.152', request=1),
                    late=dict(contracts=2, notional='210', fee='0.168', request=2))
        result = compare(**data)
        self.assertEqual(result['early_net'], Decimal('9.688'))
        self.assertEqual(result['late_net'], Decimal('-10.328'))
        self.assertEqual(result['loss_avoided'], Decimal('10.328'))
        self.assertEqual(result['secured_profit'], Decimal('9.688'))
        self.assertEqual(result['early_minus_late'], Decimal('20.016'))

    def test_existing_strict_quote_pair(self):
        def book(time, bid):
            quote = dict(request=time, asof=time+1, received=time+2,
                         bids={'levels': [[str(bid-i), '1'] for i in range(20)]},
                         asks={'levels': [[str(bid+i+1), '1'] for i in range(20)]})
            return dict(schema=1, ms=time//MIN*MIN, start=time,
                        obs={'WLD:book': quote})

        start = 2 * MIN
        trade = dict(arm='WLD', side=1, entry=100, exit_known=start+15*MIN)
        quotes = [book(start+1, 95), book(start+15*MIN+1, 110)]
        row = evaluate(quotes, trade, 100, start, start+17*MIN)['journal']['strict']
        self.assertEqual(row['status'], 'paired')
        result = compare(selection='first', pair_status=row['status'],
                         source_verified=True, reserved_contracts=1, entry_contracts=1, side=1,
                         entry_notional='100', entry_fee='0.08',
                         early=row['early'], late=row['late'])
        for field in ('early_net', 'late_net', 'missed_profit', 'loss_avoided'):
            self.assertAlmostEqual(float(result[field]), row[field])
        self.assertAlmostEqual(float(result['early_minus_late']), row['net_delta'])

    def test_unavailable_evidence_never_returns_metrics(self):
        cases = [
            ({'selection': 'repeat'}, 'not_first'),
            ({'reserved_contracts': None}, 'no_reservation'),
            ({'reserved_contracts': 0}, 'no_reservation'),
            ({'reserved_contracts': True}, 'no_reservation'),
            ({'entry_contracts': 1}, 'incomplete_size'),
            ({'entry_contracts': True}, 'incomplete_size'),
            ({'pair_status': 'unavailable'}, 'unverified_pair'),
            ({'pair_status': 'shared_book'}, 'unverified_pair'),
            ({'source_verified': False}, 'unverified_pair'),
            ({'source_verified': 1}, 'unverified_pair'),
            ({'early': None}, 'missing_pair'),
            ({'late': {}}, 'incomplete_size'),
            ({'late': dict(contracts=1, notional='100', fee='1')}, 'incomplete_size'),
            ({'early': dict(contracts=2, notional='191', request=1)}, 'missing_pair'),
            ({'late': dict(contracts=2, notional='181', fee='1')}, 'unverified_pair'),
            ({'late': dict(contracts=2, notional='181', fee='1', request=1)}, 'unverified_pair'),
            ({'late': dict(contracts=2, notional='181', fee='1', request=0)}, 'unverified_pair'),
        ]
        for changes, status in cases:
            with self.subTest(changes=changes):
                data = inputs()
                data.update(changes)
                self.assertEqual(compare(**data), {'status': status})

    def test_invalid_numeric_values_are_rejected(self):
        for changes in ({'side': True}, {'side': 0}, {'entry_notional': 0},
                        {'entry_fee': '-1'}, {'entry_fee': 'NaN'},
                        {'late': dict(contracts=2, notional='Infinity', fee=0, request=2)},
                        {'late': dict(contracts=2, notional='200', fee=True, request=2)}):
            with self.subTest(changes=changes):
                data = inputs()
                data.update(changes)
                with self.assertRaises(ValueError):
                    compare(**data)


if __name__ == '__main__':
    unittest.main()

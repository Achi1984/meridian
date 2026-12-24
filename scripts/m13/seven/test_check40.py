import unittest
from check40 import check, exit_at, funding


def bars():
    return [[100, 100, 100, 100, 1, 0] for _ in range(62)]


def rates():
    return [[h, 1, .001, 100] for h in range(121)]


class CounterTests(unittest.TestCase):
    def test_stop_gap(self):
        data = bars()
        data[0][1] = 110
        data[1][0] = 123
        self.assertEqual(exit_at(data, 94, 'base'), (1, 'stop', 123))
        self.assertEqual(exit_at(data, 94, 'wide'), (62, 'time', 94))

    def test_squeeze_and_stop_priority(self):
        data = bars()
        data[59][1] = data[59][3] = 105
        data[60][0] = 106
        data[59][4] += 15
        self.assertEqual(exit_at(data, 94, 'squeeze'), (60, 'squeeze', 106))
        data[59][1] = 111
        self.assertEqual(exit_at(data, 94, 'squeeze')[:2], (60, 'stop'))

    def test_zero_volume(self):
        data = bars()
        for row in data:
            row[4] = 0
        data[59][3] = 106
        self.assertEqual(exit_at(data, 99, 'squeeze'), (62, 'time', 99))

    def test_funding_boundaries(self):
        self.assertEqual(funding(rates(), 59, 1), 0)
        self.assertAlmostEqual(funding(rates(), 60, 1), .1)
        with self.assertRaises(ValueError):
            funding(rates()[1:], 60, 1)

    def test_fill(self):
        row = dict(mode='base', bp=10, amount=50, minutes=62, reason='time',
                   planned=5.105, fees=.095, funding=.05, net=4.955, penalty=0,
                   coin='synthetic', day='2025-01-01')
        check(row, bars(), 90, rates())
        row['net'] += .001
        with self.assertRaises(ValueError):
            check(row, bars(), 90, rates())

    def test_account_exit_before_time(self):
        data = bars()
        data[60][0] = 106
        for reason in ('day', 'peak', 'liquidation'):
            with self.subTest(reason=reason):
                penalty = .265 if reason == 'liquidation' else 0.
                row = dict(mode='base', bp=10, amount=50, minutes=60, reason=reason,
                           planned=5.105, fees=.103, funding=.05, penalty=penalty,
                           net=-3.053-penalty, coin='synthetic', day='2025-01-01')
                check(row, data, 90, rates())
                row['penalty'] += .001
                with self.assertRaises(ValueError):
                    check(row, data, 90, rates())

    def test_liquidation_at_stop_uses_stop_price(self):
        data = bars()
        data[0][1] = 111
        row = dict(mode='base', bp=10, amount=50, minutes=1, reason='liquidation',
                   planned=5.105, fees=.105, funding=0, penalty=.275,
                   net=-5.38, coin='synthetic', day='2025-01-01')
        check(row, data, 90, rates())
        with self.assertRaisesRegex(ValueError, 'exit'):
            check(dict(row, minutes=2), data, 90, rates())

    def test_breach_on_entry_or_at_time_exit(self):
        row = dict(mode='base', bp=10, amount=50, minutes=0, reason='peak',
                   planned=5.105, fees=.1, funding=0, penalty=0,
                   net=-.1, coin='synthetic', day='2025-01-01')
        check(row, bars(), 90, rates())
        check(dict(row, minutes=62, fees=.095, funding=.05, net=4.955),
              bars(), 90, rates())
        for invalid in (dict(row, minutes=-1), dict(row, reason='halt')):
            with self.assertRaisesRegex(ValueError, 'exit'):
                check(invalid, bars(), 90, rates())

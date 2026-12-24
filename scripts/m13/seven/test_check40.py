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
                   planned=5.105, fees=.095, funding=.05, net=4.955,
                   coin='synthetic', day='2025-01-01')
        check(row, bars(), 90, rates())
        row['net'] += .001
        with self.assertRaises(ValueError):
            check(row, bars(), 90, rates())

"""Small deterministic tests for the independent E verifier."""
import unittest
from datetime import date
from decimal import Decimal as D

from check235 import replay, stress, week


class IndependentSettlement(unittest.TestCase):
    def setUp(self):
        self.begin = date(2022, 1, 3)
        self.end = date(2022, 2, 13)
        self.first = 1641168000000
        self.step = 604800000

    def test_simultaneous_and_five_negative_weeks(self):
        x = [(self.first + self.step*j, D(j+1)) for j in range(6)]
        y = [(tick, -value) for tick, value in x]
        self.assertEqual(replay(self.begin, self.end, x, y),
                         dict(correlation=-1, contribution=0, net=0, dd_pct=0, no5=0, no5extra=-6))
        self.assertIsNone(stress(dict(enumerate(range(5)))))

    def test_inactive_and_losing_weeks(self):
        x = [(self.first, D(-5))]
        y = [(self.first, D(1)), (self.first+self.step, D(-1))]
        result = replay(self.begin, self.end, x, y)
        self.assertEqual(result['contribution'], 1)
        self.assertEqual(result['dd_pct'], D('0.5'))
        self.assertAlmostEqual(float(result['correlation']), -(3/5)**0.5)
        self.assertIsNone(result['no5'])

    def test_calendar_and_range(self):
        self.assertEqual(week(date(2022, 12, 31)), week(date(2023, 1, 1)))
        self.assertEqual(week(date(2023, 1, 1))+1, week(date(2023, 1, 2)))
        with self.assertRaises(ValueError):
            replay(self.begin, self.end, [(self.first-1, D(2))], [(self.first, D(2))])


if __name__ == '__main__':
    unittest.main()

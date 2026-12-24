import unittest
from gates95 import choose, funding_ok, liquid, scaled


class GateTest(unittest.TestCase):
    def test_exact_limits(self):
        v = [1000] * 55 + [500] * 5
        self.assertTrue(liquid(v, 5))
        self.assertFalse(liquid(v, 5.01))
        self.assertFalse(liquid([1001] * 55 + [500] * 5, 4))
        self.assertTrue(liquid([1000] * 55 + [500, 500, 500, 0, 0], 5))
        self.assertFalse(liquid([0] * 55 + [500] * 5, 1))

    def test_gaps(self):
        for v in [None, [], [1] * 59, [1] * 61, [None] + [1] * 59,
                  [float('nan')] * 60, [float('inf')] * 60, [-1] * 60]:
            self.assertFalse(liquid(v, 0.01))
            self.assertEqual(scaled(v, 5, 0.02), 0)

    def test_scale_independent_of_ratio_gate(self):
        v = [5000] * 55 + [1000] * 5
        self.assertEqual(scaled(v, 30, 0.04), 5)
        self.assertEqual(scaled(v, 7, 0.02), 7)
        self.assertEqual(scaled(v, 20, 0), 10)
        for rv in [None, float('nan'), -0.02, float('inf')]:
            self.assertEqual(scaled(v, 20, rv), 0)

    def test_funding(self):
        for x in [-0.005, -0.006, None, float('nan'), float('inf')]:
            self.assertFalse(funding_ok(x))
        self.assertTrue(funding_ok(-0.00499))
        self.assertTrue(funding_ok(0))

    def test_symbol_overlap_and_rejection_does_not_extend(self):
        rows = [(0,'A','OKX',0,10,5), (1,'A','Binance',1,20,99),
                (2,'A','Binance',10,15,2), (3,'B','Binance',0,10,1)]
        self.assertEqual(choose(reversed(rows)), {0, 2, 3})

    def test_priority(self):
        rows = [(0,'A','Binance',0,1,1), (1,'A','OKX',0,2,2),
                (2,'B','OKX',0,1,3), (3,'B','Binance',0,2,3),
                (4,'B','Binance',0,1,3)]
        self.assertEqual(choose(rows), {1, 3})

    def test_invalid_rows(self):
        row = (1,'A','OKX',0,1,1)
        for rows in [[row,row], [row[:-1]+(-1,)], [row[:4]+(0,1)]]:
            with self.assertRaises(ValueError):
                choose(rows)

import unittest
from fractions import Fraction
from oracle import execute


class DepthOracle(unittest.TestCase):
    def test_consumption(self):
        for side, prices in (("buy", (12, 14, 17)), ("sell", (17, 14, 12))):
            levels = tuple(zip(prices, (2, 1, 4)))
            units = [p for p, count in levels for _ in range(count)]
            for q in range(1, 10):
                selected = units[:q]
                result = execute(side, q, levels, 7)
                self.assertEqual(result, (len(selected), sum(selected),
                                         Fraction(7, 10000)*sum(selected)))
                self.assertIsInstance(result[2], Fraction)

    def test_bounds(self):
        self.assertEqual(execute("sell", 3, (), 0), (0, 0, Fraction(0)))
        self.assertEqual(execute("buy", 5, ((1, 3),), 10000), (3, 3, Fraction(3)))
        n = 2**64+1
        self.assertEqual(execute("sell", n, ((n, n),), 0), (n, n*n, Fraction(0)))

    def test_bad_arguments(self):
        for idx, bad in enumerate((("BUY", "hold", None), (0, -1, 1., True),
                                    (None, [], ([1, 1],), ((1,),), ((0, 2),),
                                     ((1, False),), ((1, -3),), ((1.2, 1),)),
                                    (-1, 10001, 0., False))):
            for value in bad:
                args = ["buy", 1, ((3, 4),), 10]
                args[idx] = value
                with self.subTest(args=args), self.assertRaises(ValueError):
                    execute(*args)

    def test_tail_after_full_fill(self):
        for side, wrong in (("buy", 3), ("sell", 5)):
            for extra in ((wrong, 1), (4, 2), (5, 0)):
                with self.assertRaises(ValueError):
                    execute(side, 1, ((4, 1), extra), 1)

import math
import unittest
from decimal import Decimal

from btc_ref import state


class BtcPhaseTests(unittest.TestCase):
    def test_three_phases(self):
        for current, expected in ((95, -1), (99, 0), (100, 0), (101, 0), (105, 1)):
            with self.subTest(current=current):
                self.assertEqual(state(100, current), expected)

    def test_strict_boundaries(self):
        for current, expected in (
            (math.nextafter(98.0, -math.inf), -1),
            (98.0, 0),
            (math.nextafter(98.0, math.inf), 0),
            (math.nextafter(102.0, -math.inf), 0),
            (102.0, 0),
            (math.nextafter(102.0, math.inf), 1),
        ):
            with self.subTest(current=current):
                self.assertEqual(state(100.0, current), expected)

    def test_exact_decimal_and_large_prices(self):
        self.assertEqual(state(Decimal("0.1"), Decimal("0.098")), 0)
        self.assertEqual(state(Decimal("0.1"), Decimal("0.102")), 0)
        self.assertEqual(state(Decimal("0.1"), Decimal("0.097999999999999999")), -1)
        self.assertEqual(state(Decimal("0.1"), Decimal("0.102000000000000001")), 1)
        self.assertEqual(state(10**400, 103 * 10**398), 1)

    def test_float_values_are_not_rounded_to_decimal(self):
        self.assertEqual(state(0.1, 0.098), -1)


if __name__ == "__main__":
    unittest.main()

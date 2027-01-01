import unittest
from decimal import Decimal

from turn_ref import classify


class TestClassify(unittest.TestCase):
    def test_independent_trends(self):
        cases = [
            ((0.125, 0.0, 0.0625, 0.0), (True, True)),
            ((0.0, 0.125, 0.0625, 0.0), (True, False)),
            ((0.125, 0.0, 0.0, 0.0625), (False, True)),
            ((0.0, 0.125, 0.0, 0.0625), (False, False)),
        ]
        for inputs, expected in cases:
            with self.subTest(inputs=inputs):
                result = classify(*inputs)
                self.assertIsInstance(result, tuple)
                self.assertEqual(result, expected)
                self.assertTrue(all(type(value) is bool for value in result))

    def test_strict_comparisons(self):
        self.assertEqual(classify(0.0, 0.0, 0.0, 0.0), (False, False))
        self.assertEqual(classify(0.125, 0.0625, 0.0625, 0.0), (True, False))
        self.assertEqual(classify(0.125, 0.0, 0.0625, 0.0625), (False, True))

    def test_negative_returns(self):
        self.assertEqual(classify(-0.0625, -0.125, -0.125, -0.25), (True, False))
        self.assertEqual(classify(-0.125, -0.0625, -0.25, -0.125), (False, True))

    def test_decimal_returns(self):
        inputs = map(Decimal, ("0.03", "0.01", "0.02", "0.00"))
        self.assertEqual(classify(*inputs), (True, False))


if __name__ == "__main__":
    unittest.main()

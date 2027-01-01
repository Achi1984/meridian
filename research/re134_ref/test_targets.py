import unittest

from targets import targets


class TargetsTests(unittest.TestCase):
    def test_permanent_and_conditional_discounts(self):
        cases = [
            (0.25, 0.25, 2, 1, (0.25, 0.25)),
            (0.50, 0.50, 2, 1, (0.25, 0.25)),
            (0.75, 0.75, 2, 1, (0.50, 0.50)),
            (1.00, 1.00, 2, 1, (0.75, 0.75)),
            (0.75, 1.00, 1, 2, (0.50, 1.00)),
            (0.75, 0.75, 1, 1, (0.50, 0.75)),
        ]
        for q, breadth, short, long, expected in cases:
            with self.subTest(q=q, breadth=breadth, short=short, long=long):
                self.assertEqual(targets(q, breadth, short, long), expected)

    def test_floor_applies_independently(self):
        self.assertEqual(targets(0.30, 0.40, 2, 1), (0.25, 0.25))
        self.assertEqual(targets(0.30, 0.40, 1, 2), (0.25, 0.40))
        self.assertEqual(targets(1.00, 0.40, 2, 1), (0.75, 0.25))


if __name__ == "__main__":
    unittest.main()

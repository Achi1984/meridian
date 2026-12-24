import unittest
from math import inf, nan

from reference import policy


class PolicyTest(unittest.TestCase):
    def test_skip(self):
        self.assertEqual(policy(365, 10_000_000, 0.049, 1, True)[0], True)
        self.assertEqual(policy(364, 10_000_000, 0.049, 1, True)[0], False)
        self.assertEqual(policy(365, 9_999_999, 0.049, 1, True)[0], False)
        self.assertEqual(policy(365, 10_000_000, 0.05, 1, True)[0], False)
        self.assertEqual(policy(365, 10_000_000, 0.049, 1, False)[0], False)

    def test_half(self):
        self.assertEqual(policy(1, 1, 0.05, 1, False), (False, False))
        self.assertEqual(policy(1, 1, 0.05, 0, False), (False, True))
        self.assertEqual(policy(1, 1, 0.01, 0, True), (False, True))
        self.assertEqual(policy(1, 1, 0.05, 1, True), (False, True))
        self.assertEqual(policy(1, 1, 0.01, 1, True), (False, False))
        self.assertEqual(policy(1, 1, 0.01, -1, False), (False, False))

    def test_missing_or_nonfinite(self):
        for bad in (None, nan, inf, -inf):
            self.assertEqual(policy(400, 2e7, bad, 1, True), (False, False))
            self.assertEqual(policy(bad, 2e7, 0.01, 1, True)[0], False)
            self.assertEqual(policy(400, bad, 0.01, 1, True)[0], False)
            self.assertEqual(policy(1, 1, 0.01, bad, True), (False, False))
        self.assertEqual(policy(400, 2e7, 0.01, None, True), (True, False))
        self.assertEqual(policy(1, 1, nan, 0, True), (False, True))


if __name__ == "__main__":
    unittest.main()

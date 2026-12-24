import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import failed  # noqa: E402


class FailedTest(unittest.TestCase):
    base = dict(open_price=100, high=112, close=98, prior_high=105, volume=200, median_volume=100)

    def call(self, **kw):
        return failed(**{**self.base, **kw})

    def test_positive(self):
        self.assertTrue(self.call())

    def test_close_not_below_open(self):
        self.assertFalse(self.call(close=100))
        self.assertFalse(self.call(open_price=98))

    def test_high_not_above_prior(self):
        self.assertFalse(self.call(high=105))
        self.assertFalse(self.call(high=104))

    def test_close_not_below_prior(self):
        self.assertFalse(self.call(open_price=110, close=105))
        self.assertFalse(self.call(open_price=120, close=106))

    def test_volume_threshold(self):
        self.assertTrue(self.call(volume=200))
        self.assertFalse(self.call(volume=199.9))

    def test_non_positive(self):
        for k in self.base:
            for bad in (0, -1):
                self.assertFalse(self.call(**{k: bad}), (k, bad))

    def test_returns_bool(self):
        self.assertIs(self.call(), True)
        self.assertIs(self.call(volume=1), False)


if __name__ == "__main__":
    unittest.main()

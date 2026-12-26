import unittest
from tails import stats


class Timing(unittest.TestCase):
    def test_symmetric_trim_and_rank(self):
        r = stats(list(range(-9, 11))[::-1])
        self.assertEqual(r, dict(n=20, delta=10, worse=9, p10=-8, worst5=-35, best5=40, trimmed=5))

    def test_too_few_to_trim(self):
        self.assertIsNone(stats([1]*10)['trimmed'])

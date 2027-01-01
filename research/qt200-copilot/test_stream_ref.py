import random
import unittest

from stream_ref import Filter


class StreamingFilterTests(unittest.TestCase):
    def test_warmup_and_first_comparison(self):
        regime = Filter()
        self.assertEqual([regime.push(price) for price in range(1, 21)], [0] * 20)
        self.assertEqual(regime.push(21), 1)

        regime = Filter()
        self.assertEqual([regime.push(price) for price in range(21, 1, -1)], [0] * 20)
        self.assertEqual(regime.push(1), -1)

    def test_strict_extremes_hold_and_reverse_state(self):
        regime = Filter()
        for price in [10] * 20:
            self.assertEqual(regime.push(price), 0)
        self.assertEqual(regime.push(10), 0)
        self.assertEqual(regime.push(11), 1)
        self.assertEqual(regime.push(11), 1)
        self.assertEqual(regime.push(10), 1)
        self.assertEqual(regime.push(9), -1)
        self.assertEqual(regime.push(9), -1)
        self.assertEqual(regime.push(11), -1)
        self.assertEqual(regime.push(12), 1)

    def test_old_extremes_expire_after_twenty_observations(self):
        regime = Filter()
        for price in [100] + [10] * 19:
            regime.push(price)
        self.assertEqual(regime.push(11), 0)
        self.assertEqual(regime.push(12), 1)

        regime = Filter()
        for price in [1] + [10] * 19:
            regime.push(price)
        self.assertEqual(regime.push(9), 0)
        self.assertEqual(regime.push(8), -1)

    def test_matches_independent_batch_reference(self):
        rng = random.Random(123)
        prices = [rng.randrange(1, 30) for _ in range(1000)]
        regime = Filter()
        expected = 0
        for index, price in enumerate(prices):
            previous = prices[max(0, index - 20):index]
            if len(previous) == 20:
                if all(price > old for old in previous):
                    expected = 1
                elif all(price < old for old in previous):
                    expected = -1
            self.assertEqual(regime.push(price), expected, f"index {index}")

    def test_instances_are_independent(self):
        rising, falling = Filter(), Filter()
        for _ in range(20):
            rising.push(10)
            falling.push(10)
        self.assertEqual(rising.push(11), 1)
        self.assertEqual(falling.push(9), -1)
        self.assertEqual(rising.push(10), 1)
        self.assertEqual(falling.push(10), -1)


if __name__ == "__main__":
    unittest.main()

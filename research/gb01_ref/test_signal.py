import unittest

from research.gb01_ref.signal import signal


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.high = [101.0] * 31
        self.low = [99.0] * 31
        self.close = [100.0] * 31
        self.volume = [10.0] * 30 + [25.0]
        self.btc = [100.0] * 31

    def result(self):
        return signal(self.high, self.low, self.close, self.volume, self.btc)

    def test_long_and_short_with_flat_or_agreeing_btc(self):
        for price, direction in ((102.0, 1), (98.0, -1)):
            self.close[-1] = price
            for btc in (100.0, 100.0 + direction):
                with self.subTest(direction=direction, btc=btc):
                    self.btc[-1] = btc
                    self.assertEqual(self.result(), direction)

    def test_opposing_btc_blocks_each_direction(self):
        for price, btc in ((102.0, 99.0), (98.0, 101.0)):
            with self.subTest(price=price):
                self.close[-1] = price
                self.btc[-1] = btc
                self.assertEqual(self.result(), 0)

    def test_btc_compares_closes_exactly_15_minutes_apart(self):
        self.close[-1] = 102.0
        self.btc[-17] = 50.0
        self.btc[-16] = 101.0
        self.btc[-2] = 99.0
        self.assertEqual(self.result(), 0)
        self.btc[-16] = 99.0
        self.btc[-17] = 101.0
        self.btc[-2] = 101.0
        self.assertEqual(self.result(), 1)

    def test_breakout_is_strict(self):
        for price in (99.0, 100.0, 101.0):
            with self.subTest(price=price):
                self.close[-1] = price
                self.assertEqual(self.result(), 0)

    def test_only_prior_15_highs_and_lows_are_used(self):
        self.high[-17] = 200.0
        self.high[-1] = 200.0
        self.close[-1] = 102.0
        self.assertEqual(self.result(), 1)
        self.high[-16] = 102.0
        self.assertEqual(self.result(), 0)
        self.high[-16] = 101.0
        self.low[-17] = 1.0
        self.low[-1] = 1.0
        self.close[-1] = 98.0
        self.assertEqual(self.result(), -1)
        self.low[-16] = 98.0
        self.assertEqual(self.result(), 0)

    def test_volume_threshold_uses_prior_30_and_is_inclusive(self):
        self.close[-1] = 102.0
        self.assertEqual(self.result(), 1)
        self.volume[-1] = 24.99
        self.assertEqual(self.result(), 0)
        self.volume[-1] = 25.0
        self.volume[0] = 11.0
        self.assertEqual(self.result(), 0)

    def test_nonpositive_prior_volume_mean_blocks_signal(self):
        self.close[-1] = 102.0
        for previous in (0.0, -1.0):
            with self.subTest(previous=previous):
                self.volume = [previous] * 30 + [25.0]
                self.assertEqual(self.result(), 0)

    def test_incomplete_or_nonfinite_input_blocks_signal(self):
        self.close[-1] = 102.0
        for name in ("high", "low", "close", "volume", "btc"):
            values = getattr(self, name)
            for invalid in (values[:-1], values + [0.0],
                            values[:-1] + [float("nan")],
                            values[:-1] + [float("inf")]):
                with self.subTest(name=name, invalid=invalid[-1]):
                    setattr(self, name, invalid)
                    self.assertEqual(self.result(), 0)
            setattr(self, name, values)


if __name__ == "__main__":
    unittest.main()

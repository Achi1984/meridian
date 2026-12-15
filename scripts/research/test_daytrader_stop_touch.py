import unittest

from daytrader_stop_touch import MINUTE as M, stop_touch


def candle(at, high=102, low=98, volume=10, confirmed="1"):
    return [str(at), "100", str(high), str(low), "100", str(volume), "1", "1", confirmed]


class StopTouchTest(unittest.TestCase):
    def test_short_partial_and_exclusive_bounds(self):
        rows = [candle(2*M, high=110), candle(M, high=105), candle(0, high=106)]
        report = stop_touch({"code":"0", "data":rows}, "short", 105, 25_000, 2*M+500)
        self.assertEqual(report["activationMinute"], "timing_unknown")
        self.assertEqual(report["confirmedTouchBarStart"], M)
        self.assertEqual(report["confirmedTouchBarEndExclusive"], 2*M)
        self.assertFalse(report["earliestTouchBarKnown"])
        self.assertEqual(report["unobservedTailFrom"], 2*M)

    def test_long_touch_after_clear_partial_and_zero_trade_candle(self):
        rows = [candle(0), candle(M, low=90, volume=0), candle(2*M, low=95)]
        report = stop_touch(rows, "long", "95", 100, 3*M)
        self.assertEqual(report["activationMinute"], "no_touch")
        self.assertEqual(report["confirmedTouchBarStart"], 2*M)
        self.assertTrue(report["earliestTouchBarKnown"])
        self.assertIsNone(report["unobservedTailFrom"])

    def test_missing_before_touch_and_unclosed_candle(self):
        rows = [candle(0, confirmed="0"), candle(2*M, high=106)]
        report = stop_touch(rows, "short", "105", 0, 3*M)
        self.assertEqual(report["missingCandles"], 2)
        self.assertEqual(report["firstMissingMinute"], 0)
        self.assertFalse(report["earliestTouchBarKnown"])
        self.assertEqual(report["confirmedTouchBarStart"], 2*M)

    def test_exact_activation_and_conflicting_duplicates(self):
        rows = [candle(M, low=95)] * 2
        report = stop_touch(rows, "long", "95", M, 3*M)
        self.assertEqual(report["completeCandles"], 1)
        self.assertTrue(report["earliestTouchBarKnown"])
        with self.assertRaises(ValueError):
            stop_touch(rows + [candle(M)], "long", "95", M, 3*M)

    def test_only_partial_or_no_touch(self):
        for rows, until in (([candle(0, high=109)], M-1), ([candle(0)], M)):
            result = stop_touch(rows, "short", 105, 500, until)
            self.assertIsNone(result["confirmedTouchBarStart"])
            self.assertFalse(result["earliestTouchBarKnown"])

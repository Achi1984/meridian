import unittest

from scripts.audit2336.reference import (
    Candle, buy_pressure, window_return, is_squeeze_signal,
    trailing_stop_exit, run,
)


def flat(n, price=100.0, vol=100.0, buy=50.0):
    return [Candle(price, price, price, price, vol, buy) for _ in range(n)]


def rising(n, buy_share, start=100.0, step=0.1, vol=100.0):
    out = []
    for k in range(n):
        o = start + step * k
        out.append(Candle(o, o + step, o, o + step, vol, vol * buy_share))
    return out


class BuyPressure(unittest.TestCase):
    def test_incomplete_window(self):
        self.assertIsNone(buy_pressure(flat(59), 58))

    def test_ratio_and_window_boundary(self):
        c = flat(61, buy=50.0)
        c[0] = Candle(100, 100, 100, 100, 1000.0, 1000.0)  # außerhalb für i=60
        self.assertAlmostEqual(buy_pressure(c, 60), 0.5)
        self.assertGreater(buy_pressure(c, 59), 0.5)  # Minute 0 noch drin

    def test_zero_volume(self):
        self.assertIsNone(buy_pressure(flat(60, vol=0.0, buy=0.0), 59))

    def test_return_uses_first_open(self):
        c = rising(60, 0.5)
        self.assertAlmostEqual(window_return(c, 59), c[59].close / c[0].open - 1)


class Signal(unittest.TestCase):
    def test_thresholds(self):
        c = rising(60, 0.7)
        self.assertTrue(is_squeeze_signal(c, 59, 0.65, 0.02))
        self.assertFalse(is_squeeze_signal(c, 59, 0.75, 0.02))
        self.assertFalse(is_squeeze_signal(c, 59, 0.65, 0.5))

    def test_static_filters(self):
        c = rising(60, 0.7)
        self.assertFalse(is_squeeze_signal(c, 59, 0.6, 0.0, min_oi=1e6))
        self.assertTrue(is_squeeze_signal(c, 59, 0.6, 0.0, oi=2e6, min_oi=1e6))
        self.assertFalse(is_squeeze_signal(c, 59, 0.6, 0.0, funding=0.01, max_funding=0.0))


class Trailing(unittest.TestCase):
    E = Candle(100, 100, 100, 100, 1, 0)  # Einstiegsminute, Trail 10 % -> Stop 110

    def test_low_effective_only_next_minute(self):
        # Minute 1: Tief 90 und Hoch 100. Bei sofortiger Wirkung (Stop 99) wäre
        # Minute 1 getroffen. Erst ab Minute 2 gilt Stop 99.
        c = [self.E, Candle(100, 100, 90, 95, 1, 0), Candle(95, 98, 95, 95, 1, 0)]
        self.assertEqual(trailing_stop_exit(c, 0, 100.0, 0.10, 0.10)[2], "ende")
        c[2] = Candle(95, 99.5, 95, 95, 1, 0)
        j, px, why = trailing_stop_exit(c, 0, 100.0, 0.10, 0.10)
        self.assertEqual((j, why), (2, "stop"))
        self.assertAlmostEqual(px, 99.0)

    def test_entry_minute_low_counts_from_next_minute(self):
        # Tief der Einstiegsminute 100 -> Stop 101 ab Minute 1 (Trail 1 %).
        c = [self.E, Candle(100, 111, 100, 105, 1, 0)]
        j, px, why = trailing_stop_exit(c, 0, 100.0, 0.10, 0.01)
        self.assertEqual((j, why), (1, "stop"))
        self.assertAlmostEqual(px, 101.0)

    def test_initial_stop_and_gap(self):
        c = [self.E, Candle(100, 111, 100, 105, 1, 0)]
        j, px, why = trailing_stop_exit(c, 0, 100.0, 0.10, 0.10)
        self.assertEqual((j, why), (1, "stop"))
        self.assertAlmostEqual(px, 110.0)
        g = [self.E, Candle(115, 116, 114, 115, 1, 0)]
        self.assertAlmostEqual(trailing_stop_exit(g, 0, 100.0, 0.10, 0.10)[1], 115.0)

    def test_stop_never_loosens(self):
        c = [self.E, Candle(100, 100, 90, 95, 1, 0),   # Stop -> 99
             Candle(95, 95, 94, 94, 1, 0),             # Tief 94 -> 103.4, bleibt 99
             Candle(94, 99.5, 94, 99, 1, 0)]
        j, px, why = trailing_stop_exit(c, 0, 100.0, 0.10, 0.10)
        self.assertEqual((j, why), (3, "stop"))
        self.assertAlmostEqual(px, 99.0)


class Run(unittest.TestCase):
    def _series(self):
        c = rising(60, 0.7)           # Signal in Minute 59
        last = c[-1].close
        c += [Candle(last, last, last, last, 100, 50) for _ in range(5)]
        return c

    def test_entry_at_open_i_plus_2(self):
        c = self._series()
        t = run(c, 0.65, 0.02, 0.5, 0.5)
        self.assertEqual(t[0].signal_minute, 59)
        self.assertEqual(t[0].entry_minute, 61)
        self.assertEqual(t[0].entry_price, c[61].open)

    def test_signal_at_last_minutes_has_no_entry(self):
        c = rising(60, 0.7)
        self.assertEqual(run(c, 0.65, 0.02, 0.5, 0.5), [])
        self.assertEqual(run(c + c[:1], 0.65, 0.02, 0.5, 0.5), [])

    def test_multi_trigger_single_position(self):
        c = rising(120, 0.7)  # Signal in jeder Minute ab 59
        t = run(c, 0.65, 0.02, 10.0, 10.0)
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0].reason, "ende")

    def test_retrigger_after_exit_not_same_minute(self):
        c = rising(70, 0.7)
        c[63] = Candle(c[63].open, c[63].open * 1.2, c[63].open, c[63].close, 100, 70)
        t = run(c, 0.65, 0.0, 0.1, 0.1)
        self.assertEqual((t[0].exit_minute, t[0].reason), (63, "stop"))
        for a, b in zip(t, t[1:]):
            self.assertGreater(b.entry_minute, a.exit_minute)


if __name__ == "__main__":
    unittest.main()

"""Unabhängige Signalreferenz (M19.201). Nur synthetische Daten, kein Betrieb."""
import unittest


def indicators(bars):
    """bars: Liste (open, high, low, close). Rückgabe je Bar (ema, atr, entry, channel_exit)."""
    out = []
    closes = []
    ema = atr = None
    a_ema = 2.0 / 201.0
    for i, (_o, high, low, close) in enumerate(bars):
        if i == 0:
            ema = close
            atr = high - low
        else:
            pc = closes[-1]
            tr = max(high - low, abs(high - pc), abs(low - pc))
            ema = a_ema * close + (1 - a_ema) * ema
            atr = (atr * 13 + tr) / 14.0
        closes.append(close)
        entry = i >= 20 and close > max(closes[i - 20:i]) and close > ema
        exit_ = i >= 9 and close <= min(closes[i - 9:i + 1])
        out.append((ema, atr, bool(entry), bool(exit_)))
    return out


class TestIndicators(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(indicators([]), [])

    def test_start_values(self):
        r = indicators([(1, 12, 8, 10), (10, 13, 9, 11)])
        self.assertEqual(r[0][:2], (10, 4))
        self.assertAlmostEqual(r[1][0], 10 + 2 / 201)
        self.assertAlmostEqual(r[1][1], (4 * 13 + 4) / 14)

    def test_tr_includes_prev_close(self):
        r = indicators([(0, 10, 9, 10), (0, 21, 20, 21)])
        self.assertAlmostEqual(r[1][1], (1 * 13 + 11) / 14)

    def test_entry_and_exit_timing(self):
        up = [(c, c + 1, c - 1, c) for c in range(100, 125)]
        r = indicators(up)
        self.assertFalse(r[19][2])
        self.assertTrue(r[20][2])
        self.assertFalse(any(x[3] for x in r))
        down = [(c, c + 1, c - 1, c) for c in range(125, 100, -1)]
        r = indicators(down)
        self.assertFalse(r[8][3])
        self.assertTrue(r[9][3])
        self.assertFalse(any(x[2] for x in r))

    def test_entry_needs_strict_and_ema(self):
        flat = [(5, 6, 4, 5)] * 21
        self.assertFalse(indicators(flat)[20][2])
        self.assertTrue(indicators(flat)[20][3])
        bars = [(100, 101, 99, 100)] * 20 + [(100, 101, 99, 100.5)]
        self.assertTrue(indicators(bars)[20][2])


if __name__ == "__main__":
    unittest.main()

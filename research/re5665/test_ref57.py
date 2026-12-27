import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref57 import signals


class Ref57(unittest.TestCase):
    def test_sma_warmup_and_strict(self):
        c = [10.0] * 199 + [10.0]
        self.assertFalse(any(s[0] for s in signals(c, [None] * 200)))  # gleich = nicht über
        c = [10.0] * 199 + [11.0]
        r = signals(c, [None] * 200)
        self.assertTrue(r[199][0])
        self.assertFalse(any(s[0] for s in r[:199]))

    def test_sma_includes_today(self):
        c = list(range(1, 201))  # Mittel 100,5; heute 200
        self.assertTrue(signals(c, [None] * 200)[-1][0])

    def test_breakout_strict_and_hold(self):
        c = [10.0] * 20 + [10.0, 11.0, 10.5, 10.5]
        r = signals(c, [None] * len(c))
        self.assertFalse(r[20][1])      # gleich Max: kein Ausbruch
        self.assertTrue(r[21][1])       # über Max
        self.assertTrue(r[22][1])       # gehalten
        self.assertTrue(r[23][1])

    def test_breakout_needs_20_prior(self):
        c = [1.0] * 19 + [5.0]
        self.assertFalse(signals(c, [None] * 20)[19][1])

    def test_exit_strict_below_min10(self):
        c = [10.0] * 20 + [11.0] + [11.0] * 9 + [11.0, 10.9]
        r = signals(c, [None] * len(c))
        self.assertTrue(r[-2][1])
        self.assertFalse(r[-1][1])      # 10.9 < Min(11.0 ×10)
        c2 = c[:-1] + [11.0]            # gleich Min: halten
        self.assertTrue(signals(c2, [None] * len(c2))[-1][1])

    def test_breadth(self):
        c = [10.0] * 199 + [11.0] * 3
        b = [None] * 199 + [0.5, 0.49, None]
        r = signals(c, b)
        self.assertEqual([x[2] for x in r[199:]], [True, False, False])
        self.assertTrue(r[201][0])

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            signals([1.0], [])


if __name__ == "__main__":
    unittest.main()

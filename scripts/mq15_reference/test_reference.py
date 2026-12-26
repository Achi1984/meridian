import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import signal, simulate

M = 900000


def bars(n=140):
    return [dict(time=k * M, open=100.0, high=100.0, low=100.0, close=100.0, volume=10.0) for k in range(n)]


def with_signal(b, i):
    b[i - 4]["open"] = 100.0
    b[i - 1].update(open=103.0, high=103.0, close=102.0, volume=20.0)
    return b


class T(unittest.TestCase):
    def test_signal(self):
        b = with_signal(bars(), 110)
        self.assertTrue(signal(b, 110))
        self.assertFalse(signal(b, 111))
        self.assertFalse(signal(with_signal(bars(), 99), 99))
        c = with_signal(bars(), 110); c[109]["volume"] = 14.9
        self.assertFalse(signal(c, 110))

    def test_simulate_costs_and_funding(self):
        b = with_signal(bars(), 110)
        b[126]["open"] = 110.0
        r = {111 * M: 0.001, 126 * M: 0.001, 110 * M: 0.5}
        t = simulate(b, r, 1.0)
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0][:2], (110 * M, 126 * M))
        qty = 10.0
        exp = qty * 10 - 2 * 0.0007 * 1000 - 0.001 * qty * 100 - 0.001 * qty * 110
        self.assertAlmostEqual(t[0][2], exp)

    def test_open_trade_ignored(self):
        b = with_signal(bars(120), 110)
        self.assertEqual(simulate(b, {}, 1.0), [])


if __name__ == "__main__":
    unittest.main()

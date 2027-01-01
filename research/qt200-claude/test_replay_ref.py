import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts' / 'reversal120'))
import replay_ref as r


def bar(o=100., h=100., l=100., c=100., v=10.):
    return dict(open=o, high=h, low=l, close=c, volume=v)


def series(n=120):
    bars = [bar() for _ in range(n)]
    for i in (100, 101, 110):  # Signalbar ist i-1
        bars[i - 1] = bar(102.5, 103, 99, 101.5, 30)
    return bars


class T(unittest.TestCase):
    def test_entries_and_spacing(self):
        bars = series()
        self.assertEqual(r.entries(bars, 97, 115), [100, 110])

    def test_bounds_inclusive(self):
        bars = series()
        self.assertEqual(r.entries(bars, 100, 100), [100])
        self.assertEqual(r.entries(bars, 101, 109), [101])
        self.assertEqual(r.entries(bars, 102, 109), [])

    def test_lookback(self):
        with self.assertRaises(ValueError):
            r.entries(series(), 96, 100)

    def test_matches_paper(self):
        try:
            import paper
        except Exception:
            self.skipTest('paper nicht importierbar')
        bars = series()
        for b in bars:
            b['time'] = 0
        ref = r.entries(bars, 97, 119)
        exp, free = [], 97
        for i in range(97, 120):
            if i >= free and paper.signal(bars, i):
                exp.append(i)
                free = i + 8
        self.assertEqual(ref, exp)

    def test_result(self):
        self.assertEqual(r.result([], 7), 1000.0)
        self.assertAlmostEqual(r.result([(100, 110, 0)], 0), 1100)
        self.assertAlmostEqual(r.result([(100, 100, 0)], 10), 1000 - 1 - 1.0)
        self.assertAlmostEqual(r.result([(100, 100, 0.1)], 0), 999)
        self.assertAlmostEqual(r.result([(100, 110, 0), (110, 121, 0)], 0), 1210)
        self.assertAlmostEqual(r.result([(100, 50, 0), (10, 20, 0)], 0), 500 * 2)


if __name__ == '__main__':
    unittest.main()

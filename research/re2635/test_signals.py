import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import signals  # noqa: E402


def flat(c):
    return (c, c, c, c)


def candle(c, spread=0.5):
    return (c - 0.1, c + spread, c - spread, c)


def series():
    # Abwärtstrend, dann kräftiger Anstieg, dann Rückgang
    closes = [100 - i * 0.5 for i in range(60)]
    closes += [70 + i * 2 for i in range(40)]
    closes += [150 - i * 3 for i in range(40)]
    return [candle(c) for c in closes]


class SignalsTest(unittest.TestCase):
    def test_leer_und_laenge(self):
        self.assertEqual(signals([]), [])
        rows = series()
        res = signals(rows)
        self.assertEqual(len(res), len(rows))
        for t in res:
            self.assertEqual(len(t), 3)
            self.assertTrue(all(isinstance(x, bool) for x in t))

    def test_konstante_reihe(self):
        res = signals([flat(10.0)] * 80)
        self.assertEqual(res[0], (False, False, True))
        self.assertTrue(all(r == (False, False, True) for r in res))

    def test_erste_kerze_kein_kreuz(self):
        self.assertEqual(signals([candle(5.0)])[0][0], False)

    def test_kreuz_und_ausstieg(self):
        res = signals(series())
        crosses = [i for i, r in enumerate(res) if r[0]]
        exits = [i for i, r in enumerate(res) if r[2]]
        self.assertEqual(len(crosses), 1)
        self.assertGreater(crosses[0], 60)
        self.assertFalse(res[crosses[0]][2])  # beim Kreuz kein Ausstieg
        self.assertTrue(res[crosses[0]][1])   # klarer Anstieg: Filter erfüllt
        self.assertTrue(any(i > crosses[0] for i in exits))
        self.assertTrue(res[-1][2])

    def test_filter_gegen_handrechnung(self):
        rows = series()
        res = signals(rows)
        ema20 = ema50 = None
        hao = hac = None
        for (o, h, l, c), r in zip(rows, res):
            if ema20 is None:
                ema20 = ema50 = c
                hao = (o + c) / 2
                prev = None
            else:
                prev = (ema20, ema50)
                ema20 += (c - ema20) * 2 / 21
                ema50 += (c - ema50) * 2 / 51
                hao = (hao + hac) / 2
            hac = (o + h + l + c) / 4
            cross = prev is not None and prev[0] <= prev[1] and ema20 > ema50
            self.assertEqual(r[0], cross)
            self.assertEqual(r[1], cross and hac > ema20 and hac > hao)
            self.assertEqual(r[2], ema20 <= ema50)

    def test_filter_ist_teilmenge_des_kreuzes(self):
        for r in signals(series()):
            if r[1]:
                self.assertTrue(r[0])

    def test_zukunftsunabhaengigkeit(self):
        rows = series()
        full = signals(rows)
        for n in range(1, len(rows) + 1):
            self.assertEqual(signals(rows[:n]), full[:n])
        # Änderung späterer Kerzen verändert frühere Signale nicht
        k = 70
        changed = rows[:k] + [candle(1.0 + j) for j in range(len(rows) - k)]
        self.assertEqual(signals(changed)[:k], full[:k])

    def test_handberechnung_ha_open(self):
        # Zwei Kerzen: HA open1=(O+C)/2, HA open2=(haO1+haC1)/2 - über Filter prüfbar
        res = signals([(10, 12, 8, 10), (10, 12, 8, 10)])
        self.assertEqual(res[0][:2], (False, False))


if __name__ == "__main__":
    unittest.main()

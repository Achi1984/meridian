import unittest
from signal_utc import evaluate


class UTC(unittest.TestCase):
    def setUp(self):
        self.p = {t:100. for t in range(0,86401,60)}

    def test_up(self):
        self.p[1800] = 101
        self.p[86400] = 102
        for bp in (11,33):
            self.assertAlmostEqual(evaluate(self.p,0)[bp]['filtered'],20-2020*bp/10000)

    def test_flat_or_down(self):
        for price in (99,100):
            self.p[1800] = price
            self.p[86400] = 120
            r = evaluate(self.p,0)[11]
            self.assertEqual(r['filtered'],0)
            self.assertGreater(r['unconditional'],0)

    def test_entry(self):
        self.p[1800] = 101
        self.p[84600] = 110
        self.assertLess(evaluate(self.p,0)[11]['filtered'],-90)

    def test_gap(self):
        del self.p[60]
        with self.assertRaises(ValueError):
            evaluate(self.p,0)

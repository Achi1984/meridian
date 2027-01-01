import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regime_flags import flags

UP = [0.01] * 4


def f(btc=0.01, eth=0.01, alts=UP, algo=0.0, pb=0.0, pe=0.0, hb=0.0, he=0.0):
    return flags(btc, eth, alts, algo, pb, pe, hb, he)


class T(unittest.TestCase):
    def test_stark(self):
        self.assertEqual(f(), (False, False, False))

    def test_algo_vorn_ohne_schwaeche(self):
        self.assertEqual(f(algo=0.5)[:2], (False, False))

    def test_schwach(self):
        self.assertEqual(f(btc=-0.01, eth=-0.01, alts=[-0.01] * 4, algo=0.0)[:2], (True, True))

    def test_schwach_algo_nicht_vorn(self):
        self.assertEqual(f(btc=-0.01, eth=-0.02, alts=[-0.01] * 4, algo=-0.01)[:2], (True, False))

    def test_algo_gleichheit(self):
        self.assertEqual(f(btc=-0.01, eth=-0.02, alts=[-0.01] * 4, algo=-0.01)[1], False)

    def test_null_ist_nicht_positiv(self):
        self.assertTrue(f(btc=0.0, eth=0.0, alts=[0.0] * 4)[0])

    def test_alts_grenze(self):
        self.assertFalse(f(btc=0.01, eth=-0.01, alts=[0.01, 0.01, 0.01, -0.01])[0])  # 2 Kriterien
        self.assertTrue(f(btc=0.01, eth=-0.01, alts=[0.01, 0.01, -0.01, -0.01])[0])  # 1 Kriterium

    def test_zwei_kriterien_genuegen(self):
        self.assertFalse(f(btc=0.01, eth=0.01, alts=[-0.01] * 4)[0])

    def test_erholung(self):
        self.assertTrue(f(pb=-0.02, pe=0.01, hb=0.001, he=0.001)[2])

    def test_erholung_gleichheit(self):
        self.assertFalse(f(pb=-0.01, pe=0.01, hb=0.001, he=0.001)[2])
        self.assertFalse(f(pb=-0.02, hb=0.0, he=0.001)[2])
        self.assertFalse(f(pb=-0.02, hb=0.001, he=0.0)[2])

    def test_erholung_unabhaengig(self):
        self.assertEqual(f(btc=-0.01, eth=-0.01, alts=[-0.01] * 4, pb=-0.02, hb=0.1, he=0.1),
                         (True, True, True))

    def test_ungueltig(self):
        for kw in ({"btc": True}, {"eth": None}, {"algo": "1"}, {"pb": math.nan},
                   {"pe": math.inf}, {"hb": -math.inf}, {"he": False},
                   {"alts": [0.1] * 3}, {"alts": [0.1] * 5}, {"alts": [0.1, 0.1, 0.1, True]},
                   {"alts": [0.1, 0.1, 0.1, math.nan]}, {"alts": "abcd"}, {"alts": None}):
            with self.assertRaises(ValueError, msg=kw):
                f(**kw)


if __name__ == "__main__":
    unittest.main()

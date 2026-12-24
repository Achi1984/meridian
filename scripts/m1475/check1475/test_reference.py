import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import blocks  # noqa: E402

NAN = float("nan")
INF = float("inf")


class BlocksTest(unittest.TestCase):
    def test_beide_true(self):
        self.assertEqual(blocks(100, 80, 100, 0.01), (True, True))

    def test_kleiner_rueckgang_nur_erste(self):
        self.assertEqual(blocks(100, 95, 100, 0.01), (True, False))

    def test_oi_gestiegen(self):
        self.assertEqual(blocks(100, 110, 100, 0.01), (False, False))

    def test_gleich_erste_true(self):
        self.assertEqual(blocks(100, 100, 100, 0.01), (True, False))

    def test_grenze_genau(self):
        self.assertEqual(blocks(100, 90, 100, 0.01), (True, True))

    def test_funding_nicht_positiv(self):
        self.assertEqual(blocks(100, 80, 100, 0), (False, False))
        self.assertEqual(blocks(100, 80, 100, -0.01), (False, False))

    def test_funding_fehlt_oder_nicht_endlich(self):
        for f in (None, NAN, INF, -INF):
            self.assertEqual(blocks(100, 80, 100, f), (False, False))

    def test_ungueltiges_volumen_sperrt_nur_zweite(self):
        for v in (None, NAN, INF, 0, -5):
            self.assertEqual(blocks(100, 80, v, 0.01), (True, False))

    def test_ungueltiges_oi(self):
        for bad in (None, NAN, INF, 0, -1):
            self.assertEqual(blocks(bad, 80, 100, 0.01), (False, False))
            self.assertEqual(blocks(100, bad, 100, 0.01), (False, False))

    def test_rueckgabe_sind_bool(self):
        r = blocks(100, 80, 100, 0.01)
        self.assertTrue(all(type(x) is bool for x in r))


if __name__ == "__main__":
    unittest.main()

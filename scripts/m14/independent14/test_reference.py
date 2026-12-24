import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference import entry  # noqa: E402


def base(**changes):
    p = [100] * 7201
    for i, v in changes.items():
        p[int(i[1:])] = v
    return p


class EntryTest(unittest.TestCase):
    def test_short_ohne_stopp(self):
        self.assertIsNone(entry(base(), None, "short"))

    def test_short_ab_stopp(self):
        p = base(i5=200, i6=200, i7=200)
        self.assertEqual(entry(p, 5, "short"), 9)

    def test_short_erster_treffer_am_stopp(self):
        self.assertEqual(entry(base(), 5, "short"), 6)

    def test_short_grenze_inklusive(self):
        p = base()
        p[1440] = 105
        for i in range(5, 1440):
            p[i] = 200
        self.assertEqual(entry(p, 5, "short"), 1441)

    def test_short_jenseits_1440(self):
        self.assertIsNone(entry(base(), 1441, "short"))

    def test_short_kein_treffer(self):
        p = [200] * 7201
        p[0] = 100
        self.assertIsNone(entry(p, 1, "short"))

    def test_long_grenze_inklusive(self):
        self.assertEqual(entry(base(i10=105), None, "long"), 11)

    def test_long_ignoriert_index0_und_ueber_1440(self):
        self.assertIsNone(entry(base(i1441=500), 3, "long"))

    def test_long_unter_schwelle(self):
        self.assertIsNone(entry(base(i10=104.99), None, "long"))

    def test_long_erster_treffer(self):
        self.assertEqual(entry(base(i7=110, i3=106), None, "long"), 4)

    def test_decimal_ueber_str(self):
        p = [0.1] * 7201
        p[2] = 0.105
        self.assertEqual(entry(p, None, "long"), 3)

    def test_ungueltig(self):
        with self.assertRaises(ValueError):
            entry(base(), 0, "short")
        with self.assertRaises(ValueError):
            entry(base(), 1, "x")
        with self.assertRaises(ValueError):
            entry([1] * 5, None, "long")
        with self.assertRaises(ValueError):
            entry(base(i3=0), None, "long")


if __name__ == "__main__":
    unittest.main()

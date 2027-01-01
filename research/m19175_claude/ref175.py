"""Unabhängige Referenz: Tagesauswahl Long/Short (M19.172-173).

rows: dict symbol -> (open, high, close, high20, high7).
high20/high7 sind die Hochs der 20 bzw. 7 Tage vor dem Signaltag (ohne ihn).
Rückgabe: (Longsymbol oder None, Shortsymbol oder None).
"""
import unittest
from decimal import Decimal


def _d(x):
    return x if isinstance(x, Decimal) else Decimal(str(x))


def select(rows):
    longs, shorts = [], []
    for sym, (o, h, c, h20, h7) in rows.items():
        o, h, c, h20, h7 = map(_d, (o, h, c, h20, h7))
        if h20 > 0 and c > h20:
            longs.append((-(c / h20), sym))
        if h7 > 0 and h > h7 and c < o and c < h7:
            shorts.append((-(h / h7), sym))
    return (min(longs)[1] if longs else None,
            min(shorts)[1] if shorts else None)


class SelectTest(unittest.TestCase):
    def test_leer(self):
        self.assertEqual(select({}), (None, None))

    def test_long_groesstes_verhaeltnis(self):
        rows = {"A": (10, 12, 11, 10, 20), "B": (10, 12, 12, 10, 20),
                "C": (10, 12, 10, 10, 20)}  # C: close == high20, kein Signal
        self.assertEqual(select(rows), ("B", None))

    def test_short_bedingungen(self):
        rows = {
            "A": (10, 12, 9, 100, 11),    # ok, 12/11
            "B": (10, 13, 9, 100, 11),    # ok, 13/11 größer
            "C": (10, 12, 10, 100, 11),   # close == open
            "D": (10, 12, 11, 100, 11),   # close == high7
            "E": (10, 11, 9, 100, 11),    # high == high7
        }
        self.assertEqual(select(rows), (None, "B"))

    def test_gleichstand_alphabetisch_exakt(self):
        rows = {"Z": (1, 1, 11, 10, 99), "M": (1, 1, 11, 10, 99),
                "K": (1, 1, 2.2, 2, 99)}  # 11/10 == 2.2/2 exakt
        self.assertEqual(select(rows)[0], "K")

    def test_exakt_statt_float(self):
        # 0.3/0.1 und 0.6/0.2 sind als Dezimalzahl beide exakt 3
        rows = {"B": (1, 1, 0.3, 0.1, 99), "A": (1, 1, 0.6, 0.2, 99)}
        self.assertEqual(select(rows)[0], "A")

    def test_long_und_short_gleiches_symbol(self):
        rows = {"X": (12, 13, 11, 10, 12)}  # long: 11>10, short: 13>12, 11<12, 11<12
        self.assertEqual(select(rows), ("X", "X"))

    def test_short_gleichstand(self):
        rows = {"S2": (10, 12, 9, 100, 11), "S1": (10, 12, 9, 100, 11)}
        self.assertEqual(select(rows)[1], "S1")


if __name__ == "__main__":
    unittest.main()

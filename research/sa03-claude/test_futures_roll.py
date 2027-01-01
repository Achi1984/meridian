import sys, os, unittest
from decimal import Decimal as D
sys.path.insert(0, os.path.dirname(__file__))
from futures_roll import roll_pnl, RollPriceMissing


class T(unittest.TestCase):
    def test_long_negative_path(self):
        r = roll_pnl("long", 2, 10, 10, [10, -5, 10], 10, 15, 16)
        self.assertEqual(r["gross"], D(20))  # kein Gewinn aus Lücke 10→15
        self.assertEqual(r["fees"], D("1.224"))
        self.assertEqual(r["net"], D("18.776"))

    def test_short_mirrors(self):
        r = roll_pnl("short", 2, 10, 10, [10, -5, 10], 10, 15, 16)
        self.assertEqual(r["gross"], D(-20))
        self.assertEqual(r["fees"], D("1.224"))

    def test_negative_roll_price_uses_abs_notional(self):
        r = roll_pnl("long", 1, 10, 10, [], -5, -5, 10)
        self.assertEqual(r["fees"], D("0.012") * (10 + 5 + 5 + 10))

    def test_missing_roll_price_blocks(self):
        for kw in ({"roll_out": None}, {"roll_in": None}):
            a = dict(side="long", qty=2, mult=10, entry=10, path=[], roll_out=10, roll_in=15, close=16)
            a.update(kw)
            with self.assertRaises(RollPriceMissing):
                roll_pnl(**a)
        with self.assertRaises(RollPriceMissing):
            roll_pnl("short", 2, 10, 10, [10, None], 10, 15, 16)


if __name__ == "__main__":
    unittest.main()

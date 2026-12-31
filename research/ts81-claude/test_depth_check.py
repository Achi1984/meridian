import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import depth_check as d
import json

SPEC = {"ctVal": "10", "ctMult": "1", "lotSz": "1", "minSz": "1"}
DATA = json.loads((Path(__file__).parent / "depth_3e005060.json").read_text())


class T(unittest.TestCase):
    def test_floor(self):
        n, v = d.contracts_at_best(Decimal("1000"), Decimal("0.1176"), SPEC)
        self.assertEqual((n, v), (Decimal(850), Decimal(10)))  # 850,34

    def test_walk_levels_and_vwap(self):
        r = d.side(DATA[0], "kaufen", Decimal("1000"))
        self.assertEqual(r["kontrakte"], "850")
        self.assertEqual(r["stufen"], 4)  # 68+89+354+468=979 >= 850
        self.assertEqual(r["nicht_gedeckt"], "0")
        self.assertGreater(Decimal(r["vwap"]), Decimal("0.1176"))

    def test_budget_violation_flag(self):
        r = d.side(DATA[0], "kaufen", Decimal("1000"))
        self.assertEqual(r["budgetverletzung"], Decimal(r["notional_usdt"]) > 1000)

    def test_sell_uses_bids(self):
        r = d.side(DATA[1], "verkaufen", Decimal("100"))
        self.assertEqual(r["bester_preis"], "0.2566")
        self.assertEqual(r["kontrakte"], "389")
        self.assertEqual(r["stufen"], 1)
        self.assertEqual(r["vwap"], "0.2566")
        self.assertFalse(r["budgetverletzung"])

    def test_insufficient_depth(self):
        item = {"spec": SPEC, "book": {"asks": [["1", "5", "0", "1"]], "bids": []}}
        r = d.side(item, "kaufen", Decimal("1000"))
        self.assertEqual(r["nicht_gedeckt"], "95")
        self.assertIn("hinweis", r)

    def test_timing(self):
        o = d.analyse(DATA)
        self.assertEqual(o["buchzeit_abstand_ms"], 45)
        self.assertEqual(o["instrumente"][0]["buch_bis_empfang_ms"], 108)
        self.assertEqual(o["fills"], "keine behauptet")


if __name__ == "__main__":
    unittest.main()

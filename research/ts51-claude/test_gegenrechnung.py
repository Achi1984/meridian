import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gegenrechnung as g


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = g.load()
        cls.res = g.analyse(cls.rows)

    def test_anzahl(self):
        self.assertEqual(len(self.rows), 39)
        self.assertEqual(len(self.res["accounts"]), 3)

    def test_netto_stimmt(self):
        for k, v in self.res["accounts"].items():
            self.assertTrue(v["net_check_ok"], k)

    def test_funding_vorzeichen(self):
        r = {"gross": "0", "funding_paid": "-1", "entry_fee": "", "exit_fee": "", "fees": "1", "slippage": "0"}
        self.assertAlmostEqual(g.net_calc(r), 0.0)

    def test_doppelte_kosten(self):
        r = {"gross": "10", "funding_paid": "1", "entry_fee": "0.5", "exit_fee": "0.5", "fees": "", "slippage": ""}
        self.assertAlmostEqual(g.net_calc(r, 2.0), 7.0)

    def test_ohne_top3_und_bester_tag(self):
        rows = [{"strategy_id": "a", "exit_ms": str(i * 86400000 + 1000), "gross": str(x), "funding_paid": "0",
                 "entry_fee": "", "exit_fee": "", "fees": "0", "slippage": "0", "net": str(x)}
                for i, x in enumerate([5, 4, 3, 2, -1])]
        r = g.analyse_account(rows)
        self.assertAlmostEqual(r["net_without_top3"], 1.0)
        self.assertEqual(r["best_exit_day"], "1970-01-01")
        self.assertAlmostEqual(r["net_without_best_day"], 8.0)

    def test_schnittmenge(self):
        i = self.res["algo_exit_day_intersection"]
        self.assertIsNotNone(i)
        self.assertEqual(i["days"], sorted(set(i["days"])))
        a = {g.utc_day(r["exit_ms"]) for r in self.rows if r["strategy_id"] == i["accounts"][0]}
        b = {g.utc_day(r["exit_ms"]) for r in self.rows if r["strategy_id"] == i["accounts"][1]}
        self.assertEqual(set(i["days"]), a & b)


if __name__ == "__main__":
    unittest.main()

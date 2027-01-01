import unittest
from sa_mt import audit, example, report, settle


class MT(unittest.TestCase):
    def setUp(self):
        self.kw = dict(nav=1000, old_contract="A", new_contract="A", qty=10, next_qty=10,
                       multiplier=1, prior_mark=10, old_close=12, new_close=12,
                       fee_bps=12, financing_paid=0)

    def test_pins(self):
        r = report()
        self.assertEqual(len(r["first_observed"]), 17)
        self.assertEqual(r["first_observed"]["2026-12-21"][1], .986363)
        self.assertEqual(len(r["revisions"]), 4)
        self.assertEqual(r["prior_day_revisions"], 2)
        self.assertFalse(r["verified_closes"])
        self.assertIsNone(r["historical_corrected_net"])

    def test_finality(self):
        s = dict(id="MERIDIAN-MT-FORWARD", mode="paper", asOf="2027-01-02T03:00:00+00:00",
                 curve=[["2027-01-01", 1], ["2027-01-02", .9]], weights={"A":1, "B":0},
                 finalByMarket={"2027-01-01":{"A":True}, "2027-01-02":{"A":True,"B":True}})
        self.assertFalse(audit([s])["verified_closes"])
        s["finalByMarket"]["2027-01-01"]["B"] = True
        self.assertEqual(list(audit([s])["verified_closes"]), ["2027-01-01"])
        with self.assertRaises(ValueError):
            audit([s,s])

    def test_negative_and_short(self):
        self.assertEqual(example()["negative_price_nav"], [1000,850,1000])
        x = settle(**dict(self.kw, qty=-10, next_qty=-10, multiplier=2, prior_mark=-5))
        self.assertEqual(x["gross"], -340)

    def test_roll(self):
        r = example()["roll"]
        self.assertEqual(r["gross"], 0)
        self.assertEqual(r["turnover"], 220)
        self.assertAlmostEqual(r["nav"], 998.736)

    def test_drift(self):
        d = settle(**self.kw)
        self.assertAlmostEqual(d["exposure_weight"], 120/1020)
        self.assertEqual(d["fees"], 0)
        self.assertAlmostEqual(settle(**dict(self.kw, next_qty=9))["fees"], .0144)

    def test_missing(self):
        for k in ["new_close", "multiplier", "financing_paid", "fee_bps", "old_contract"]:
            with self.assertRaises(ValueError):
                settle(**dict(self.kw, **{k:None}))

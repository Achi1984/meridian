import unittest
from okx_eea_spot_depth import Unavailable, comparator_observation, rehearse


class SpotDepthTest(unittest.TestCase):
    def setUp(self):
        self.spec = dict(instType="SPOT", state="live", instId="COIN-USDC", baseCcy="COIN",
                         quoteCcy="USDC", lotSz="0.1", tickSz="0.01", minSz="0.1")
        self.book = dict(ts="10000", asks=[["2", "1"], ["2.50", "2"]],
                         bids=[["1.90", "1"], ["1.50", "2"]])
        self.identity = dict(instrument="COIN-USDC", asset_id="canonical-coin",
                             numeraire_id="canonical-usdc", asset_decimals=4,
                             numeraire_decimals=6, eligible=True, account_taker_fee_bps='0')

    def simulate(self, budget="7", fee="0", now=10001):
        return rehearse("COIN-USDC", self.spec, self.book, now, budget, fee)

    def test_consumes_multiple_levels_both_sides(self):
        report = self.simulate()
        self.assertEqual((report["buyBase"], report["finalQuote"]), ("3", "4.9"))
        observed = comparator_observation(report, **self.identity)
        self.assertEqual(observed["buy"]["netOutputAtoms"], observed["sell"]["inputAtoms"])
        self.assertEqual(observed["sell"]["netOutputAtoms"], "4900000")

    def test_fee_and_dust(self):
        report = self.simulate(fee="20")
        self.assertEqual(report["buyFeeBase"], "0.006")
        self.assertEqual(report["unsellableBaseDust"], "0.094")
        self.assertEqual(report["finalQuote"], "4.7405")
        self.assertEqual(comparator_observation(report, **(self.identity | dict(account_taker_fee_bps=report["feeBpsAssumption"])))["reason"], "partial_round_trip")

    def test_residual_cash_is_preserved(self):
        report = self.simulate(budget="2.01")
        self.assertEqual(report["finalQuote"], "1.91")
        self.assertEqual(comparator_observation(report, **(self.identity | dict(account_taker_fee_bps=report["feeBpsAssumption"])))["reason"], "partial_round_trip")

    def test_shallow_books(self):
        with self.assertRaisesRegex(Unavailable, "insufficient_ask_depth"):
            self.simulate(budget="10")
        self.book["bids"] = [["1.90", "0.1"]]
        with self.assertRaisesRegex(Unavailable, "insufficient_bid_depth"):
            self.simulate()

    def test_invalid_inputs(self):
        for now in (9999, 15001):
            with self.assertRaisesRegex(Unavailable, "stale_or_future_book"):
                self.simulate(now=now)
        with self.assertRaisesRegex(Unavailable, "below_buy_minimum"):
            self.simulate(budget="0.01")
        with self.assertRaisesRegex(Unavailable, "below_sell_minimum"):
            self.simulate(budget="0.2", fee="20")
        self.spec["baseCcy"] = "OTHER"
        with self.assertRaisesRegex(Unavailable, "ineligible_public_instrument"):
            self.simulate()

    def test_invalid_depth(self):
        for asks, reason in [([["2.001", "1"]], "misaligned_level"),
                             ([["2", "1"], ["1.99", "2"]], "unordered_asks"),
                             ([["1.9", "2"]], "locked_or_crossed_book")]:
            self.book["asks"] = asks
            with self.assertRaisesRegex(Unavailable, reason):
                self.simulate()

    def test_account_and_identity_required(self):
        report = self.simulate()
        for overrides, reason in [(dict(eligible=False), "account_eligibility_unverified"),
                                  (dict(instrument="X-USDC"), "market_identity_unverified"),
                                  (dict(account_taker_fee_bps=None), "account_fee_unverified"),
                                  (dict(account_taker_fee_bps="20"), "account_fee_mismatch"),
                                  (dict(asset_decimals=19), "invalid_precision"),
                                  (dict(numeraire_decimals=0), "subatomic_amount")]:
            result = comparator_observation(report, **(self.identity | overrides))
            self.assertEqual(result["reason"], reason)


if __name__ == "__main__":
    unittest.main()

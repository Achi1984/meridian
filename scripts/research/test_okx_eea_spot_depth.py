import unittest
from unittest.mock import patch
import okx_eea_spot_depth as depth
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

    def test_canonical_coin_id_requires_provider_attested_okx_usdc_market(self):
        ticker_response = {"tickers": [{
            "market": {"identifier": "okex"}, "coin_id": "bonk", "base": "BONK", "target": "USDC",
            "is_stale": False, "is_anomaly": False
        }]}
        spec = dict(instType="SPOT", state="live", instId="BONK-USDC",
                    baseCcy="BONK", quoteCcy="USDC", lotSz="1",
                    tickSz="0.00000001", minSz="1")
        book_time = depth.time.time_ns() // 1_000_000 - 10
        book = {"ts": str(book_time), "asks": [["0.00001", "10000000"]],
                "bids": [["0.0000099", "10000000"]]}
        with patch.object(depth, "public_json", return_value=ticker_response) as ticker, \
                patch.object(depth, "public_row", side_effect=[spec, book]) as rows:
            quote = depth.canonical_market_quote("bonk")
        self.assertEqual(ticker.call_args.args[0],
                         depth.COINGECKO + "/coins/bonk/tickers?exchange_ids=okex&order=volume_desc")
        self.assertEqual([call.args[0] for call in rows.call_args_list],
                         ["public/instruments", "market/books"])
        self.assertEqual(quote["marketMapping"]["canonicalAssetId"], "bonk")
        self.assertEqual(quote["marketMapping"]["instrument"], "BONK-USDC")
        self.assertEqual(quote["quoteCurrency"], "USDC")
        self.assertEqual(quote["tickSize"], "0.00000001")
        self.assertEqual(quote["bids"], [["0.0000099", "10000000"]])
        self.assertEqual(quote["asks"], [["0.00001", "10000000"]])
        self.assertEqual(quote["regionalAvailability"], "public_eea_instrument_live")
        self.assertEqual(quote["accountEligibility"], "unverified")
        self.assertEqual(quote["feeTreatment"]["status"], "modeled_unverified")
        self.assertEqual(quote["sourceTime"], book_time)

    def test_missing_or_usdt_only_route_stays_unavailable(self):
        for ticker_response in (
            {"tickers": []},
            {"tickers": [{"market": {"identifier": "okex"}, "coin_id": "other-asset",
                          "base": "SOL", "target": "USDC", "is_stale": False, "is_anomaly": False}]},
            {"tickers": [{"market": {"identifier": "okex"}, "base": "SOL", "target": "USDT",
                          "is_stale": False, "is_anomaly": False}]},
            {"tickers": [{"market": {"identifier": "other"}, "base": "SOL", "target": "USDC",
                          "is_stale": False, "is_anomaly": False}]}
        ):
            with self.subTest(ticker_response=ticker_response), \
                    patch.object(depth, "public_json", return_value=ticker_response), \
                    patch.object(depth, "public_row") as rows:
                with self.assertRaisesRegex(Unavailable, "no_verified_okx_usdc_market"):
                    depth.canonical_market_quote("missing-asset")
                rows.assert_not_called()

    def test_ambiguous_route_and_non_live_instrument_are_unavailable(self):
        tickers = {"tickers": [
            {"market": {"identifier": "okex"}, "coin_id": "canonical-asset", "base": "ONE", "target": "USDC",
             "is_stale": False, "is_anomaly": False},
            {"market": {"identifier": "okex"}, "coin_id": "canonical-asset", "base": "TWO", "target": "USDC",
             "is_stale": False, "is_anomaly": False}
        ]}
        with patch.object(depth, "public_json", return_value=tickers):
            with self.assertRaisesRegex(Unavailable, "ambiguous_provider_market_mapping"):
                depth.canonical_market_quote("canonical-asset")
        with patch.object(depth, "public_json", return_value={"tickers": [
                {"market": {"identifier": "okex"}, "coin_id": "canonical-asset", "base": "ONE", "target": "USDC",
                 "is_stale": False, "is_anomaly": False}]}), \
                patch.object(depth, "public_row", return_value={
                    "instType": "SPOT", "state": "suspend", "instId": "ONE-USDC",
                    "baseCcy": "ONE", "quoteCcy": "USDC"}):
            with self.assertRaisesRegex(Unavailable, "regional_instrument_unavailable"):
                depth.canonical_market_quote("canonical-asset")


if __name__ == "__main__":
    unittest.main()

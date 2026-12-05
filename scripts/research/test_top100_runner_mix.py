import unittest
from unittest.mock import Mock

from top100_runner_audit import asset_class, build_report
from top100_runner_paper import advance
from test_top100_runner_paper import T, signal


class SignalMixTest(unittest.TestCase):
    def test_identity_and_unknown(self):
        for asset, expected in (("ripple-usd", "usdStablecoin"), ("true-usd", "usdStablecoin"),
                                ("ripple", "floatingAsset"), ("algorand", "floatingAsset"),
                                ("pax-gold", "unclassified"), ("some-usd", "unclassified")):
            self.assertEqual(asset_class(asset), expected)

    def test_capacity_snapshot_and_legacy_report(self):
        pos = dict(eventId="rlusd", asset="ripple-usd", symbol="RLUSD-USDT")
        state = dict(cashUSDT="80", positions={"RLUSD-USDT":pos}, closed=[], startedAt=T,
                     feeBpsPerSide="20", sourceRevision="fixture", decisions={
                         "rlusd":dict(asset="ripple-usd", status="paper_entry", detectedAt=T-1),
                         "old":dict(asset="unknown", status="skipped", reason="portfolio_limit",
                                    detectedAt=T-1)})
        advance(state, [signal()], T, fetch=Mock(side_effect=OSError()), current=lambda:T)
        report = build_report(state)
        mix = report["signalMix"]
        self.assertEqual(mix["usdStablecoin"]["openPositions"], 1)
        self.assertEqual(mix["floatingAsset"]["skippedByReason"], {"portfolio_limit":1})
        new = state["decisions"][str(T)]["capacityAtSkip"]
        self.assertEqual((new["stablecoinPositions"], new["cashBelowBudget"], new["slotsFull"]),
                         (1, True, False))
        self.assertNotIn("capacityAtSkip", state["decisions"]["old"])
        self.assertEqual(sum(r["signals"] for r in mix.values()), 3)

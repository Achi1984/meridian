import json
import subprocess
import sys
import unittest

from pump_exit_short_comparison import (
    BAR, compare_episode, synthetic_episodes,
)


class PumpExitShortComparisonTest(unittest.TestCase):
    def episode(self, name="genuine-failed-breakout"):
        return next(item for item in synthetic_episodes() if item["id"] == name)

    def test_failed_breakout_compares_same_horizon_and_separate_costs(self):
        result = compare_episode(self.episode())
        hold = result["arms"]["hold"]
        exit_arm = result["arms"]["partialSpotExit"]
        short = result["arms"]["confirmedShort"]
        self.assertEqual(result["evidenceType"], "synthetic")
        self.assertEqual(hold["valuationAt"], exit_arm["valuationAt"])
        self.assertEqual(result["clocks"]["valuationAt"], hold["valuationAt"])
        self.assertEqual(exit_arm["status"], "EXECUTED")
        self.assertEqual(exit_arm["soldQuantity"], 0.5)
        self.assertEqual(exit_arm["remainingQuantity"], 0.5)
        self.assertGreater(exit_arm["fee"], 0)
        self.assertGreater(exit_arm["slippage"], 0)
        self.assertEqual(short["setup"], "twoCloses")
        self.assertEqual(short["status"], "CLOSED")
        self.assertEqual(short["entryAt"], self.episode()["entryReferenceAt"] + 23 * BAR + 100)
        self.assertGreater(short["stop"], short["entryBid"])
        self.assertLessEqual(short["qty"] * short["entryBid"], 100)
        self.assertLessEqual(short["riskAtStopUSDT"], short["riskCapUSDT"])
        self.assertEqual(short["exitEvidence"], "EXECUTABLE")
        self.assertEqual(short["exitAt"], short["timeoutAt"])
        self.assertFalse(short["fundingComplete"])
        self.assertTrue(short["provisional"])
        self.assertFalse(result["ordersPlaced"])

    def test_complete_funding_evidence_is_applied_to_closed_short(self):
        episode = self.episode()
        entry_at = episode["entryReferenceAt"] + 23 * BAR + 100
        exit_at = entry_at + 16 * BAR
        episode["fundingCoverage"] = dict(complete=True, fromAt=entry_at, throughAt=exit_at)
        episode["funding"] = [dict(at=entry_at + 8 * BAR, mark=94, rate=0.001)]
        short = compare_episode(episode)["arms"]["confirmedShort"]
        self.assertTrue(short["fundingComplete"])
        self.assertAlmostEqual(short["fundingUSDT"], short["qty"] * 94 * 0.001)
        self.assertAlmostEqual(short["netUSDT"],
                               short["netBeforeFundingUSDT"] + short["fundingUSDT"])
        self.assertFalse(short["provisional"])

    def test_rally_and_spike_without_failure_do_not_trigger_exit_or_short(self):
        episode = self.episode("continued-rally")
        result = compare_episode(episode)
        self.assertEqual(result["arms"]["partialSpotExit"]["status"], "NOT_TRIGGERED")
        self.assertEqual(result["arms"]["confirmedShort"]["status"], "NO_CONFIRMED_SETUP")
        # A high alone is not a failed breakout.
        episode["candles"][-1].update(open=100, high=130, low=99, close=125)
        episode["decisionAt"] = episode["candles"][-1]["closeAt"]
        result = compare_episode(episode)
        self.assertEqual(result["arms"]["partialSpotExit"]["status"], "NOT_TRIGGERED")
        self.assertEqual(result["arms"]["confirmedShort"]["status"], "NO_CONFIRMED_SETUP")

    def test_empty_spot_position_never_creates_a_sale(self):
        result = compare_episode(self.episode("empty-spot-position"))
        arm = result["arms"]["partialSpotExit"]
        self.assertEqual(arm["status"], "NOT_APPLICABLE_NO_INVENTORY")
        self.assertEqual(arm["soldQuantity"], 0)
        self.assertIsNone(arm["value"])

    def test_missing_stale_and_thin_books_are_unknown_not_fills(self):
        missing = self.episode("missing-spot-book")
        self.assertEqual(compare_episode(missing)["arms"]["partialSpotExit"]["status"],
                         "UNKNOWN_EXECUTION_EVIDENCE")
        for field in ("bid", "ask"):
            episode = self.episode()
            del episode["spotBooks"][0][field]
            result = compare_episode(episode)
            self.assertEqual(result["arms"]["partialSpotExit"]["status"],
                             "UNKNOWN_EXECUTION_EVIDENCE")
            for row in episode["perpBooks"]:
                if row["at"] == episode["entryReferenceAt"] + 23 * BAR:
                    del row[field]
            result = compare_episode(episode)
            self.assertEqual(result["arms"]["confirmedShort"]["status"],
                             "UNKNOWN_EXECUTION_EVIDENCE")
        thin = compare_episode(self.episode("insufficient-perp-size"))
        self.assertEqual(thin["arms"]["partialSpotExit"]["status"],
                         "UNKNOWN_INSUFFICIENT_DEPTH")
        self.assertEqual(thin["arms"]["confirmedShort"]["status"],
                         "UNKNOWN_INSUFFICIENT_DEPTH")
        stale = self.episode()
        stale["spotBooks"][0]["observedAt"] += 20_000
        self.assertEqual(compare_episode(stale)["arms"]["partialSpotExit"]["status"],
                         "UNKNOWN_EXECUTION_EVIDENCE")

    def test_gaps_contract_identity_and_adverse_gap_are_not_fills(self):
        episode = self.episode()
        episode["candles"][4]["closeAt"] += BAR
        with self.assertRaisesRegex(ValueError, "CANDLE_GAP"):
            compare_episode(episode)
        missing_contract = compare_episode(self.episode("missing-perp-contract"))
        self.assertEqual(missing_contract["arms"]["confirmedShort"]["status"],
                         "UNAVAILABLE_UNVERIFIED_CONTRACT")
        adverse = self.episode()
        adverse["spotBooks"][0]["bid"] = 80
        self.assertEqual(compare_episode(adverse)["arms"]["partialSpotExit"]["status"],
                         "UNKNOWN_ADVERSE_GAP")

    def test_entry_and_valuation_deadlines_are_hard_limits(self):
        episode = self.episode()
        episode["decisionAt"] += 2 * BAR
        self.assertEqual(compare_episode(episode)["arms"]["confirmedShort"]["status"], "NO_CONFIRMED_SETUP")
        episode = self.episode()
        episode["expiresAt"] = episode["decisionAt"] + BAR
        self.assertEqual(compare_episode(episode)["arms"]["confirmedShort"]["status"],
                         "UNKNOWN_EXECUTION_EVIDENCE")
        episode["expiresAt"] += 150
        self.assertEqual(compare_episode(episode)["arms"]["confirmedShort"]["status"], "CLOSED")
        episode["valuationAt"] = episode["expiresAt"] + BAR
        short = compare_episode(episode)["arms"]["confirmedShort"]
        self.assertEqual(short["status"], "OPEN_MARKED_PROVISIONAL")
        self.assertAlmostEqual(short["markUSDT"], short["qty"] *
                               (short["entryBid"] - episode["valuationPrice"]) - short["feesUSDT"])
        self.assertIsNone(short["netUSDT"])

    def test_already_below_breakout_is_not_a_new_spot_exit(self):
        episode = self.episode()
        episode["candles"][20].update(low=94, close=95)
        self.assertEqual(compare_episode(episode)["arms"]["partialSpotExit"]["status"], "NOT_TRIGGERED")

    def test_truncated_rally_has_unknown_outcome(self):
        episode = self.episode("continued-rally")
        episode["candles"] = episode["candles"][:25]
        self.assertEqual(compare_episode(episode)["arms"]["confirmedShort"]["status"], "UNKNOWN_INCOMPLETE_CANDLES")

    def test_asynchronous_quotes_and_exact_instruments(self):
        episode = self.episode()
        for book in episode["perpBooks"]:
            book["at"] += 50
        short = compare_episode(episode)["arms"]["confirmedShort"]
        self.assertEqual(short["status"], "CLOSED")
        for book in episode["perpBooks"]:
            book["region"] = "other"
        episode["spotBooks"][0]["instId"] = "OTHER-USDT"
        result = compare_episode(episode)["arms"]
        for name in ("confirmedShort", "partialSpotExit"):
            self.assertEqual(result[name]["status"], "UNKNOWN_EXECUTION_EVIDENCE")

    def test_lower_short_bid_and_duplicate_funding(self):
        episode = self.episode()
        episode["perpBooks"][22]["bid"] = 80
        self.assertEqual(compare_episode(episode)["arms"]["confirmedShort"]["status"], "UNKNOWN_ADVERSE_GAP")
        episode = self.episode()
        episode["fundingCoverage"] = dict(complete=True, fromAt=episode["decisionAt"],
                                          throughAt=episode["valuationAt"])
        episode["funding"] = [dict(at=episode["decisionAt"] + 2 * BAR, mark=100, rate=.01)] * 2
        self.assertIsNone(compare_episode(episode)["arms"]["confirmedShort"]["netUSDT"])

    def test_cli_executes_synthetic_cases_and_labels_them(self):
        process = subprocess.run(
            [sys.executable, "scripts/research/pump_exit_short_comparison.py", "--synthetic"],
            check=True, capture_output=True, text=True,
        )
        report = json.loads(process.stdout)
        self.assertGreaterEqual(len(report), 6)
        self.assertTrue(all(item["evidenceType"] == "synthetic" for item in report))
        self.assertTrue(all(item["ordersPlaced"] is False for item in report))


if __name__ == "__main__":
    unittest.main()

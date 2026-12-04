"""Regression tests for the offline Solana scanner archive audit."""
import unittest

from solana_scanner_outcomes import analyze


def publication(commit, published, as_of, candidates, observed_at=None):
    snapshot = {
        "schema": 1,
        "asOf": as_of,
        "observedAt": as_of + 10 if observed_at is None else observed_at,
        "sampled": len(candidates),
        "qualified": sum(row.get("reasons") == [] for row in candidates),
        "candidates": candidates,
    }
    return {"commit": commit, "publishedAtMs": published, "snapshot": snapshot}


def candidate(mint, reasons=None, *, change=1.0, net=19.0):
    return {
        "mint": mint,
        "symbol": mint.upper(),
        "reasons": [] if reasons is None else reasons,
        "windows": {"5": {"changePct": change}, "30": {"changePct": -2.0}},
        "netResaleUsdc": net,
    }


class ScannerOutcomeTests(unittest.TestCase):
    def test_first_alert_keeps_contemporaneous_shortlist_and_deduplicates_mint_time(self):
        first = publication(
            "a" * 40, 1_000_020_000,
            1_000_020,
            [candidate("signal"), candidate("peer")],
        )
        duplicate = publication(
            "b" * 40, 1_000_020_100,
            1_000_020,
            [candidate("signal"), candidate("peer")],
        )
        result = analyze([first, duplicate])
        self.assertEqual(result["archive"]["clockValidUniqueSnapshots"], 1)
        self.assertEqual(result["firstAlerts"]["distinctMints"], 2)
        signal = next(row for row in result["firstAlerts"]["rows"] if row["mint"] == "signal")
        self.assertEqual(signal["shortlistMints"], ["signal", "peer"])
        self.assertEqual(signal["comparisonMints"], ["peer"])
        self.assertEqual(signal["commit"], "a" * 40)

    def test_invalid_or_backfilled_clocks_are_rejected_without_using_future_alerts(self):
        missing_clock = publication(
            "a" * 40, 1_000_020_000, 1_000_020, [candidate("late")],
            observed_at=None,
        )
        missing_clock["snapshot"]["observedAt"] = None
        published_before_observed = publication(
            "b" * 40, 1_000_000_000, 1_000_020, [candidate("future")],
            observed_at=1_000_020,
        )
        result = analyze([missing_clock, published_before_observed])
        self.assertEqual(result["archive"]["rejectedSnapshots"], 2)
        self.assertEqual(result["firstAlerts"]["distinctMints"], 0)

    def test_first_alert_and_price_only_measure_are_not_claimed_as_forward_edge(self):
        result = analyze([publication(
            "a" * 40, 1_000_020_000, 1_000_020,
            [candidate("pump", change=25), candidate("peer", reasons=["roundTripCost"])],
        )])
        self.assertEqual(result["firstAlerts"]["priceOnlyWindowChanges"]["5"]["positive"], 1)
        self.assertEqual(
            result["firstAlerts"]["pointInTimeRoundTrip"]["alertsWithNetResaleScalar"], 1)
        self.assertFalse(result["inference"]["incrementalExecutableEdgeEstimable"])
        self.assertEqual(result["inference"]["hypotheticalEntryNotionalUpperBoundUsdc"], 20.0)
        self.assertEqual(result["inference"]["actualScannerCapitalDeployedUsdc"], 0)

    def test_legacy_accounts_remain_separate_from_scanner_alerts(self):
        result = analyze(
            [publication("a" * 40, 1_000_020_000, 1_000_020, [candidate("signal")])],
            [{"runId": 123, "accounts": {
                "A": {"missingExitQuotes": 2, "openPositions": [{}],
                      "cashIfOpenWorthZeroUsdc": 900, "realizedWithoutBestMintUsdc": -5},
            }}],
        )
        self.assertEqual(result["legacyCampaigns"]["missingExitQuotesAcrossCounterfactualAccounts"], 2)
        self.assertFalse(result["legacyCampaigns"]["scannerJoinPerformed"])
        self.assertEqual(result["firstAlerts"]["distinctMints"], 1)
        self.assertEqual(result["legacyCampaigns"]["accountResults"][0]["runId"], 123)


if __name__ == "__main__":
    unittest.main()

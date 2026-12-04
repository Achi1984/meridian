"""Regression tests for the offline Solana scanner archive audit."""
import unittest
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import solana_scanner_outcomes as outcomes
from solana_scanner_outcomes import analyze


def publication(commit, published, as_of, candidates, observed_at=None):
    candidates = [dict(row, asOf=as_of) for row in candidates]
    snapshot = {
        "schema": 1,
        "asOf": as_of,
        "observedAt": as_of + 10 if observed_at is None else observed_at,
        "sampled": len(candidates),
        "qualified": sum(row.get("reasons") == [] for row in candidates),
        "candidates": candidates,
    }
    return {"commit": commit, "publishedAtMs": published, "snapshot": snapshot}


def candidate(mint, reasons=None, *, change=1.0, net=19.0,
              phase_evidence=None, liquidity_evidence=None):
    row = {
        "mint": mint,
        "symbol": mint.upper(),
        "reasons": [] if reasons is None else reasons,
        "windows": {"5": {"changePct": change}, "30": {"changePct": -2.0}},
        "netResaleUsdc": net,
    }
    if phase_evidence is not None:
        row["phaseEvidence"] = phase_evidence
    if liquidity_evidence is not None:
        row["liquidityEvidence"] = liquidity_evidence
    return row


class ScannerOutcomeTests(unittest.TestCase):
    def test_first_alert_keeps_contemporaneous_shortlist_and_deduplicates_mint_time(self):
        first = publication(
            "a" * 40, 1_000_040_000,
            1_000_020,
            [candidate("signal"), candidate("signal"), candidate("peer")],
        )
        duplicate = publication(
            "b" * 40, 1_000_040_100,
            1_000_020,
            [candidate("signal"), candidate("peer")],
        )
        result = analyze([first, duplicate])
        self.assertEqual(result["archive"]["clockValidUniqueSnapshots"], 1)
        self.assertEqual(result["archive"]["duplicateMintTimes"], 1)
        self.assertEqual(result["firstAlerts"]["distinctMints"], 2)
        signal = next(row for row in result["firstAlerts"]["rows"] if row["mint"] == "signal")
        self.assertEqual(signal["shortlistMints"], ["signal", "peer"])
        self.assertEqual(signal["comparisonMints"], ["peer"])
        self.assertEqual([row["mint"] for row in signal["comparisonCandidates"]], ["peer"])
        self.assertEqual(signal["comparisonCandidates"][0]["netResaleUsdc"], 19.0)
        self.assertEqual(signal["commit"], "a" * 40)

    def test_invalid_or_backfilled_clocks_are_rejected_without_using_future_alerts(self):
        missing_clock = publication(
            "a" * 40, 1_000_040_000, 1_000_020, [candidate("late")],
            observed_at=None,
        )
        missing_clock["snapshot"]["observedAt"] = None
        later = publication(
            "b" * 40, 1_000_100_000, 1_000_080, [candidate("late")],
            observed_at=1_000_090,
        )
        published_before_observed = publication(
            "c" * 40, 1_000_150_000, 1_000_140, [candidate("future")],
            observed_at=1_000_151,
        )
        result = analyze([missing_clock, later, published_before_observed])
        self.assertEqual(result["archive"]["rejectedSnapshots"], 2)
        self.assertEqual(result["archive"]["clockValidUniqueSnapshots"], 1)
        self.assertEqual(result["firstAlerts"]["distinctMints"], 0)

    def test_unverified_first_eligible_timestamp_cannot_be_backfilled(self):
        first = publication(
            "a" * 40, 1_000_040_000, 1_000_020,
            [candidate("signal", reasons=["shortHistory"])],
        )
        unverified_alert = publication(
            "b" * 40, 1_000_100_000, 1_000_080,
            [candidate("signal")], observed_at=None,
        )
        unverified_alert["snapshot"]["observedAt"] = None
        later = publication(
            "c" * 40, 1_000_160_000, 1_000_140,
            [candidate("signal")],
        )
        result = analyze([first, unverified_alert, later])
        self.assertEqual(result["firstAlerts"]["distinctMints"], 0)
        self.assertEqual(result["firstObservations"]["unverifiedAlertMints"], 1)

    def test_migration_after_first_alert_is_unknown_and_never_backdated(self):
        first = publication(
            "a" * 40, 1_000_040_000, 1_000_020,
            [candidate("signal", phase_evidence={
                "phase": "Migrated",
                "source": "public-list-fixture",
                "observedAt": 1_000_030,
                "migrationAt": 1_000_040,
            })],
        )
        later = publication(
            "b" * 40, 1_000_100_000, 1_000_080,
            [candidate("signal", phase_evidence={
                "phase": "Migrated",
                "source": "public-list-fixture",
                "observedAt": 1_000_090,
                "migrationAt": 1_000_040,
            })],
        )
        result = analyze([first, later])
        signal, = result["firstAlerts"]["rows"]
        self.assertEqual(signal["phase"], "unknown")
        self.assertEqual(signal["phaseEvidenceReason"], "migration_not_yet_observed")
        self.assertEqual(result["firstAlerts"]["phaseEvidence"]["alertCounts"]["Migrated"], 0)

    def test_phase_and_liquidity_require_same_observation_receipts(self):
        observed_at = 1_000_030
        evidence = {
            "phase": "New Pairs",
            "source": "public-list-fixture",
            "observedAt": observed_at,
        }
        stale_liquidity = {
            "liquidityUsd": 25_000,
            "source": "pool-fixture",
            "observedAt": observed_at - 60,
        }
        result = analyze([publication(
            "a" * 40, 1_000_040_000, 1_000_020,
            [candidate("signal", phase_evidence=evidence,
                       liquidity_evidence=stale_liquidity)],
        )])
        signal, = result["firstAlerts"]["rows"]
        self.assertEqual(signal["phase"], "New Pairs")
        self.assertIsNone(signal["liquidityUsd"])
        self.assertEqual(
            result["firstAlerts"]["phaseEvidence"]["alertsWithUnknownLiquidity"], 1)

    def test_first_alert_and_price_only_measure_are_not_claimed_as_forward_edge(self):
        result = analyze([publication(
            "a" * 40, 1_000_040_000, 1_000_020,
            [candidate("pump", change=25), candidate("peer", reasons=["roundTripCost"])],
        )])
        self.assertEqual(result["firstAlerts"]["priceOnlyWindowChanges"]["5"]["positive"], 1)
        self.assertEqual(
            result["firstAlerts"]["pointInTimeRoundTrip"]["alertsWithNetResaleScalar"], 1)
        self.assertFalse(result["inference"]["incrementalExecutableEdgeEstimable"])
        self.assertEqual(result["inference"]["hypotheticalEntryNotionalUpperBoundUsdc"], 20.0)
        self.assertEqual(result["inference"]["actualScannerCapitalDeployedUsdc"], 0)

    def test_later_qualified_snapshot_is_not_backdated_to_first_sighting(self):
        first = publication(
            "a" * 40, 1_000_040_000, 1_000_020,
            [candidate("signal", reasons=["shortHistory"])],
        )
        later = publication(
            "b" * 40, 1_000_100_000, 1_000_080,
            [candidate("signal")],
        )
        result = analyze([first, later])
        signal, = result["firstAlerts"]["rows"]
        self.assertEqual(signal["asOf"], 1_000_080)
        self.assertEqual(result["firstObservations"]["unqualifiedAtFirstObservation"], 1)

    def test_legacy_accounts_remain_separate_from_scanner_alerts(self):
        result = analyze(
            [publication("a" * 40, 1_000_040_000, 1_000_020, [candidate("signal")])],
            [{"runId": 123, "accounts": {
                "A": {"missingExitQuotes": 2, "openPositions": [{}],
                      "cashIfOpenWorthZeroUsdc": 900, "realizedWithoutBestMintUsdc": -5},
            }}],
        )
        self.assertEqual(result["legacyCampaigns"]["missingExitQuotesAcrossCounterfactualAccounts"], 2)
        self.assertFalse(result["legacyCampaigns"]["scannerJoinPerformed"])
        self.assertEqual(result["firstAlerts"]["distinctMints"], 1)
        self.assertEqual(result["legacyCampaigns"]["accountResults"][0]["runId"], 123)

    def test_archive_reader_uses_only_local_first_parent_publications(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            def git(*args, env=None):
                return subprocess.check_output(
                    ["git", "-C", str(repo), *args], env=env).decode().strip()

            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            path = repo / outcomes.SCANNER_PATH
            for index in range(2):
                snapshot = publication(
                    "x" * 40, 1_000_040_000 + index * 60_000,
                    1_000_020 + index * 60,
                    [candidate(f"mint-{index}")],
                )["snapshot"]
                path.write_text(json.dumps(snapshot))
                git("add", outcomes.SCANNER_PATH)
                seconds = 1_000_040 + index * 60
                env = {
                    **os.environ,
                    "GIT_AUTHOR_DATE": f"@{seconds} +0000",
                    "GIT_COMMITTER_DATE": f"@{seconds} +0000",
                }
                git("commit", "-qm", "publish", env=env)
            revision = git("rev-parse", "HEAD")
            rows = outcomes.read_publications(str(repo), revision)
            self.assertEqual(len(rows), 2)
            self.assertEqual(
                [row["snapshot"]["asOf"] for row in rows], [1_000_020, 1_000_080])

    def test_legacy_reader_checks_prior_versions_but_returns_pinned_final(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            def git(*args, env=None):
                return subprocess.check_output(
                    ["git", "-C", str(repo), *args], env=env).decode().strip()

            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            path = repo / "solana-abc-123.json"
            for index in range(2):
                path.write_text(json.dumps({
                    "runId": 123,
                    "updatedAt": 100 + index,
                    "accounts": {"A": {"realizedUsdc": index}},
                }))
                git("add", path.name)
                env = {
                    **os.environ,
                    "GIT_AUTHOR_DATE": f"@{100 + index} +0000",
                    "GIT_COMMITTER_DATE": f"@{100 + index} +0000",
                }
                git("commit", "-qm", "publish", env=env)
            revision = git("rev-parse", "HEAD")
            campaign, = outcomes.read_legacy_campaigns(str(repo), revision)
            self.assertEqual(campaign["updatedAt"], 101)
            self.assertEqual(campaign["_archiveVersionCount"], 2)


if __name__ == "__main__":
    unittest.main()

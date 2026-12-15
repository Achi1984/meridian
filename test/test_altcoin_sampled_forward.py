import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
import altcoin_sampled_forward as forward
import altcoin_sampled_history as replay

STEP = replay.STEP
BASE = 1_800_000_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def publication(index=0, rank=300, candidate=True):
    end = BASE + (13 + index) * STEP
    observed = end + 500
    rows = [[end - STEP * (13 - i), 100.0, 100.0, 10.0] for i in range(13)]
    if candidate:
        rows[-1] = [end - STEP, 100.0, 102.0, 25.0]
    candle = {"startAt": iso(end - STEP), "endAt": iso(end), "openQuote": rows[-1][1],
              "closeQuote": rows[-1][2], "volumeQuote": rows[-1][3],
              "exchange": "okx", "symbol": "XYZ-USDT", "quoteCurrency": "USDT",
              "source": "okx-eea-history-candles"}
    market = {"exchange": "okx", "symbol": "XYZ-USDT", "base": "XYZ", "quote": "USDT",
              "identitySource": "coingecko-okex-bulk", "observedAt": iso(end - 1000)}
    asset = {"id": "xyz", "symbol": "xyz", "rank": rank, "fresh": True,
             "observedAt": iso(end - 1000), "rankObservedAt": iso(end - 1000),
             "intervals": {"status": "available", "market": market,
                           "fiveMinute": candle, "observedAt": iso(observed)}}
    report = {"observedAt": iso(observed), "publicationSlotMs": end,
              "coverage": {"duplicateIds": [], "duplicateRanks": [],
                           "duplicateSymbols": {}, "staleAssets": []},
              "assets": [asset]}
    state = {"updatedAt": iso(observed), "publicationSlotMs": end,
             "observations": {"pilotAttemptId": "xyz", "pilotAttemptSlotMs": end,
                              "series": {"xyz": {"exchange": "okx", "symbol": "XYZ-USDT",
                                                  "quote": "USDT", "bars": rows}}}}
    return (f"{index:040x}", end + 1000, report, state)


class SampledForwardTest(unittest.TestCase):
    def test_decisions_match_pinned_replay_for_both_rank_bands(self):
        for rank, expected_band in ((300, "101-500"), (700, "501-1000")):
            sha, published, report, state = publication(rank=rank)
            new_state, result = forward.forward(report, None, source_state=state)
            replayed = replay.study([(sha, published, report, state)])["decisionRecords"][0]
            self.assertEqual(result["assessment"]["rankBand"], expected_band)
            self.assertEqual(result["assessment"]["decision"]["rawMatch"], replayed["rawMatch"])
            self.assertEqual(result["assessment"]["decision"]["rawMatch"], True)
            self.assertEqual(new_state["pending"]["barEndMs"], replayed["candleEndMs"])
            self.assertEqual(result["assessment"]["status"], "provisional")

    def test_pinned_real_publications_match_offline_replay(self):
        fixture_path = Path(__file__).parent / "fixtures" / "altcoin_sampled_publications.json"
        fixture = json.loads(fixture_path.read_text())
        self.assertEqual(len(fixture["publications"]), 2)
        for item, expected_band in zip(fixture["publications"], ("101-500", "501-1000")):
            report, source = item["report"], item["state"]
            state, result = forward.forward(report, None, source_state=source)
            replayed = replay.study(
                [(item["revision"], item["publishedMs"], report, source)])
            ident = source["observations"]["pilotAttemptId"]
            decision = next(record for record in replayed["decisionRecords"]
                            if record.get("id") == ident)
            assessment = result["assessment"]
            self.assertEqual(assessment["rankBand"], expected_band)
            self.assertEqual(assessment["decision"]["rawMatch"], decision["rawMatch"])
            self.assertEqual((state["pending"] or {}).get("rawMatch"), decision["rawMatch"])
            if expected_band == "101-500":
                _, repeated = forward.forward(report, state, source_state=source)
                self.assertEqual(repeated["assessment"]["status"], "duplicate")

    def test_no_sample_unknown_rank_ambiguity_and_gaps_are_explicit(self):
        _, _, report, state = publication()
        no_sample = copy.deepcopy(state)
        no_sample["observations"]["pilotAttemptSlotMs"] -= STEP
        self.assertEqual(forward.forward(report, None, source_state=no_sample)[1]
                         ["assessment"]["status"], "no_sample")

        stale = copy.deepcopy(report)
        stale["assets"][0]["rankObservedAt"] = iso(BASE - 2 * replay.HOUR)
        self.assertEqual(forward.forward(stale, None, source_state=state)[1]
                         ["assessment"]["status"], "unknown_rank")

        duplicate = copy.deepcopy(report)
        duplicate["assets"].append(copy.deepcopy(duplicate["assets"][0]))
        self.assertEqual(forward.forward(duplicate, None, source_state=state)[1]
                         ["assessment"]["status"], "ambiguous_identity")

        ambiguous_publication = copy.deepcopy(report)
        ambiguous_publication["coverage"]["duplicateIds"] = ["other-id"]
        self.assertEqual(forward.forward(ambiguous_publication, None, source_state=state)[1]
                         ["assessment"]["status"], "unknown_rank")

        gap = copy.deepcopy(state)
        gap["observations"]["series"]["xyz"]["bars"].pop(-3)
        self.assertEqual(forward.forward(report, None, source_state=gap)[1]
                         ["assessment"]["status"], "gaps")

    def test_receipt_confirms_after_restart_and_starts_cooldown(self):
        _, committed, report, source = publication()
        first_state, first = forward.forward(report, None, source_state=source)
        restarted = json.loads(json.dumps(first_state))
        next_report = copy.deepcopy(report)
        next_report["observedAt"] = iso(committed + 1000)
        next_report["publicationSlotMs"] += STEP
        next_source = copy.deepcopy(source)
        next_source["updatedAt"] = next_report["observedAt"]
        next_source["publicationSlotMs"] = next_report["publicationSlotMs"]
        next_source["observations"]["pilotAttemptSlotMs"] = next_report["publicationSlotMs"]
        next_state, second = forward.forward(
            next_report, restarted, (f"{'a' * 40}", committed), source_state=next_source)
        self.assertEqual(first["assessment"]["status"], "provisional")
        self.assertEqual(second["previousAssessment"]["status"], "confirmed")
        self.assertEqual(second["previousAssessment"]["firstAvailable"]["commit"], "a" * 40)
        self.assertEqual(next_state["cooldowns"]["xyz"], committed)

        _, _, later_report, later_source = publication(1)
        prior_bar = source["observations"]["series"]["xyz"]["bars"][-1]
        later_source["observations"]["series"]["xyz"]["bars"][-2] = prior_bar
        # A second breakout still meets the 5% cap.
        later_source["observations"]["series"]["xyz"]["bars"][-1][2] = 103
        later_report["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 103
        _, later = forward.forward(later_report, next_state, source_state=later_source)
        self.assertEqual(later["assessment"]["status"], "cooldown")

    def test_late_receipt_suppresses_and_duplicate_bar_is_not_replayed(self):
        _, committed, report, source = publication()
        previous, _ = forward.forward(report, None, source_state=source)
        late = report["assets"][0]["intervals"]["fiveMinute"]["endAt"]
        too_late = replay.millis(late) + 2 * STEP + 1
        later_state, result = forward.forward(report, previous, ("b" * 40, too_late),
                                              source_state=source)
        self.assertEqual(result["previousAssessment"]["status"], "suppressed")
        self.assertNotIn("xyz", later_state["cooldowns"])

        previous, _ = forward.forward(report, None, source_state=source)
        missing_state, missing = forward.forward(report, previous, source_state=source)
        self.assertEqual(missing["previousAssessment"]["status"], "suppressed")
        self.assertEqual(missing_state["unknownCooldownUntilMs"], 0)
        self.assertGreater(missing_state["cooldowns"]["xyz"], report["publicationSlotMs"])

        first, _ = forward.forward(report, None, source_state=source)
        repeat_report = copy.deepcopy(report)
        repeat_report["observedAt"] = iso(committed + 1000)
        repeat_source = copy.deepcopy(source)
        repeat_source["updatedAt"] = repeat_report["observedAt"]
        duplicate, result = forward.forward(repeat_report, first, ("c" * 40, committed),
                                            source_state=repeat_source)
        self.assertEqual(result["assessment"]["status"], "duplicate")
        self.assertIsNone(duplicate["pending"])

    def test_frozen_receipt_limits_and_global_rank_ambiguity(self):
        _, _, report, source = publication()
        observed = replay.millis(report["observedAt"])
        for field in ("rank", "identity", "clock"):
            r = copy.deepcopy(report)
            a = r["assets"][0]
            if field == "rank":
                a["rankObservedAt"] = iso(observed - replay.HOUR + 10)
            elif field == "identity":
                a["intervals"]["market"]["observedAt"] = iso(observed - 72 * replay.HOUR + 10)
            pending, _ = forward.forward(r, None, source_state=source)
            late = observed + 11 if field != "clock" else observed - 1
            _, resolution = forward.forward(r, pending, ("f" * 40, late), source_state=source)
            self.assertEqual(resolution["previousAssessment"]["status"], "suppressed", field)
            self.assertNotEqual(replay.study([("f" * 40, late, r, source)])
                                ["decisionRecords"][0].get("decisionStatus"), "warning", field)
        report["assets"].extend([{"id": "x", "rank": 50}, {"id": "y", "rank": 50}])
        self.assertEqual(forward.forward(report, None, source_state=source)[1]
                         ["assessment"]["status"], "unknown_rank")

    def test_contradictory_baseline_blocks_a_later_signal(self):
        _, committed, r, s = publication(candidate=False)
        prior, _ = forward.forward(r, None, source_state=s)
        _, _, later, source = publication(1)
        source["observations"]["series"]["xyz"]["bars"][-2][2] = 100.1
        _, result = forward.forward(later, prior, ("e" * 40, committed), source_state=source)
        self.assertEqual(result["assessment"]["status"], "conflicting_history")

    def test_cooldown_uncertainty_is_scoped_to_observed_top_rank_transition(self):
        _, committed, top, source = publication(rank=90)
        prior, _ = forward.forward(top, None, source_state=source)
        _, _, lower, state = publication(1)
        _, result = forward.forward(lower, prior, ("f" * 40, committed), source_state=state)
        self.assertEqual(result["assessment"]["status"], "unknown_prior_cooldown")
        top["assets"][0]["id"] = "another"
        prior, _ = forward.forward(top, None, source_state=source)
        _, result = forward.forward(lower, prior, ("f" * 40, committed), source_state=state)
        self.assertEqual(result["assessment"]["status"], "provisional")

    @unittest.skipUnless(os.environ.get("SAMPLED_ARCHIVE_REPO"),
                         "pinned scanner archive not present")
    def test_full_pinned_archive_matches_all_evaluable_lower_observations(self):
        revision = "bb1820b41c3cd39ce950d868a54d957cead9a381"
        def publications():
            return replay.archive(os.environ["SAMPLED_ARCHIVE_REPO"], revision, 153)
        offline = replay.study(publications())
        expected = {(r["commit"], r["id"]): (r["rank"], r["candleEndMs"], r["rawMatch"])
                    for r in offline["decisionRecords"]
                    if r.get("classifierEligible") and r["rank"] > 100}
        actual, previous, receipt = {}, None, None
        for sha, published, report, state in publications():
            previous, out = forward.forward(report, previous, receipt, source_state=state)
            receipt = (sha, published)
            a = out["assessment"]
            if a["decision"]["rawMatch"] is not None:
                actual[sha, a["assetIdentity"]["id"]] = (
                    a["rank"], a["barEndMs"], a["decision"]["rawMatch"])
        self.assertEqual(len(expected), 7)
        self.assertEqual(actual, expected)

    def test_state_deduplication_and_cooldowns_are_bounded(self):
        previous = {"protocol": forward.PROTOCOL, "observedMs": BASE,
                    "seen": [["x", "okx", f"{i}-USDT", i] for i in range(400)],
                    "cooldowns": {f"coin-{i}": BASE + i for i in range(400)}}
        state, _ = forward.forward(publication()[2], previous, source_state=publication()[3])
        self.assertLessEqual(len(state["seen"]), forward.MAX_SEEN)
        self.assertLessEqual(len(state["cooldowns"]), forward.MAX_COOLDOWNS)


if __name__ == "__main__":
    unittest.main()

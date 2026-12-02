import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))
import altcoin_broad_replay as replay


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def asset(end, close=100, volume=10, venue="okx", ident="example", rank=75):
    pair = "ABC-USDT" if venue == "okx" else "ABCUSDT"
    source = "coingecko-okex-bulk" if venue == "okx" else "coingecko-binance-ticker"
    candle_source = "okx-eea-history-candles" if venue == "okx" else "binance-klines"
    return {"id": ident, "symbol": "abc", "rank": rank, "fresh": True, "observedAt": iso(end),
            "rankObservedAt": iso(end), "intervals": {
                "status": "available", "observedAt": iso(end),
                "market": {"base": "ABC", "quote": "USDT", "exchange": venue,
                           "symbol": pair, "identitySource": source, "observedAt": iso(end)},
                "fiveMinute": {"startAt": iso(end - replay.STEP), "endAt": iso(end),
                               "openQuote": 100, "closeQuote": close, "volumeQuote": volume,
                               "exchange": venue, "symbol": pair, "quoteCurrency": "USDT",
                               "source": candle_source}}}


def publications(n=32, warning=False, pump=False, skip=(), venue_change=None):
    for i in range(n):
        end = (i + 1) * replay.STEP
        close = 102 if warning and i == 12 else 113 if pump and i >= 16 else 100
        volume = 30 if warning and i == 12 else 10
        venue = "binance" if venue_change is not None and i >= venue_change else "okx"
        rows = [] if i in skip else [asset(end, close, volume, venue)]
        yield str(i), end + 60_000, {"observedAt": iso(end + 1_000), "assets": rows,
                                     "coverage": {"duplicateIds": [], "staleAssets": [],
                                                  "duplicateSymbols": {}}}


class BroadReplayTest(unittest.TestCase):
    def test_missed_pump_and_overlap_group(self):
        result = replay.study(publications(pump=True))
        events = result["events"]
        self.assertEqual(len(events), 1)
        self.assertGreater(events[0]["positiveWindows"], 1)
        self.assertIsNone(events[0]["warningCommit"])
        self.assertEqual(result["rankBands"]["1-100"]["missedEvents"], 1)
        self.assertEqual(result["warnings"], [])

    def test_warning_lead_and_false_alarm(self):
        result = replay.study(publications(warning=True, pump=True))
        self.assertEqual(result["events"][0]["warningCommit"], "12")
        self.assertEqual(result["events"][0]["leadMs"], 1_140_000)
        self.assertEqual(result["warnings"][0]["referenceClose"], 102)
        self.assertEqual(result["warnings"][0]["candleEndMs"], 13 * replay.STEP)
        self.assertEqual(result["rankBands"]["1-100"]["warnedEvents"], 1)
        false = replay.study(publications(warning=True))
        self.assertEqual(false["rankBands"]["1-100"]["falseAlarms"], 1)
        self.assertEqual(false["warnings"][0]["status"], "miss")

    def test_late_warning_never_credits_prior_onset(self):
        counts = {"1-100": __import__("collections").Counter()}
        items = [dict(published=100, hitAtMs=300, warning=False, band="1-100"),
                 dict(published=301, hitAtMs=400, warning=True, band="1-100", commit="late")]
        event = replay.event("x", ("okx", "X-USDT", "X", "USDT"), items, counts)
        self.assertIsNone(event["warningCommit"])
        self.assertEqual(counts["1-100"]["missedEvents"], 1)

    def test_venue_change_gap_and_later_missing(self):
        result = replay.study(publications(warning=True, pump=True, venue_change=14))
        self.assertEqual(result["warnings"][0]["status"], "unavailable")
        self.assertGreater(result["rankBands"]["1-100"]["unavailableHistory"], 12)
        missing = replay.study(publications(warning=True, skip=(13,)))
        self.assertEqual(missing["warnings"][0]["status"], "unavailable")
        self.assertEqual(missing["rankBands"]["unknown"]["previouslySeenAbsent"], 1)

    def test_pump_without_classifier_history_is_unscored(self):
        records = list(publications(n=32, pump=True))
        result = replay.study(records[8:])
        self.assertGreater(result["rankBands"]["1-100"]["unscoredOutcome_hit"], 0)
        self.assertTrue(result["unscoredPositiveWindows"])
        self.assertFalse(result["events"])

    def test_conflicting_duplicate_invalidates_outcome(self):
        records = list(publications(warning=True))
        duplicate = copy.deepcopy(records[13])
        duplicate[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 101
        records.insert(14, (duplicate[0] + "b", duplicate[1] + 1, duplicate[2]))
        result = replay.study(records)
        self.assertEqual(result["rankBands"]["1-100"]["conflictingBar"], 1)
        self.assertEqual(result["warnings"][0]["status"], "unavailable")

    def test_conflict_invalidates_earlier_reference_and_baseline(self):
        records = list(publications(warning=True, pump=True))
        for index in (11, 12):
            with self.subTest(conflicting_index=index):
                duplicate = copy.deepcopy(records[index])
                duplicate[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 103
                conflicted = list(records)
                conflicted.insert(13, ("conflict", records[12][1] + 1, duplicate[2]))
                result = replay.study(conflicted)
                self.assertEqual(result["warnings"][0]["status"], "conflicted")
                self.assertEqual(result["totals"]["warningsUnscored"], 1)
                self.assertGreater(result["totals"]["outcome_conflicted"], 0)
                self.assertEqual(result["totals"]["eligible"],
                                 sum(result["totals"]["outcome_" + x] for x in
                                     ("hit", "miss", "immature", "unavailable", "conflicted")))
                self.assertEqual(result["totals"]["mature"],
                                 result["totals"]["outcome_hit"] + result["totals"]["outcome_miss"])

    def test_stale_future_late_and_backfill_rejected(self):
        end = 13 * replay.STEP
        row = asset(end)
        self.assertIsNone(replay.extract(row, end, end + 2 * replay.STEP + 1))
        for field in ("observedAt", "rankObservedAt"):
            bad = copy.deepcopy(row)
            bad[field] = iso(end + 60_001)
            self.assertIsNone(replay.extract(bad, end + 1_000, end + 60_000))
        bad = copy.deepcopy(row)
        bad["rankObservedAt"] = iso(end - replay.RANK_TTL)
        self.assertIsNone(replay.extract(bad, end + 1_000, end + 60_000))
        bad = copy.deepcopy(row)
        bad["intervals"]["market"]["observedAt"] = iso(end - replay.MAPPING_TTL)
        self.assertIsNone(replay.extract(bad, end + 1_000, end + 60_000))
        rows = list(publications(warning=True))
        sha, published, report = rows[13]
        report["assets"][0]["intervals"]["fiveMinute"]["endAt"] = iso(published + replay.STEP)
        report["assets"][0]["intervals"]["fiveMinute"]["bars"] = [asset(14 * replay.STEP)]
        result = replay.study(rows)
        self.assertEqual(result["warnings"][0]["status"], "unavailable")
        self.assertGreater(result["rankBands"]["1-100"]["unavailableObservation"], 0)

    def test_identity_conflicts_rank_policy_and_unknowns(self):
        records = list(publications(1))
        sha, timestamp, report = records[0]
        report["assets"].append(copy.deepcopy(report["assets"][0]))
        result = replay.study(records)
        self.assertEqual(result["rankBands"]["1-100"]["ambiguousIdentity"], 1)
        report["assets"][1]["id"] = "other"
        result = replay.study(records)
        self.assertEqual(result["rankBands"]["1-100"]["ambiguousIdentity"], 2)
        row = asset(replay.STEP, ident="tether-gold", rank=501)
        report["assets"] = [row]
        result = replay.study(records)
        self.assertEqual(result["rankBands"]["501-1000"]["policyExcluded"], 1)
        self.assertEqual(replay.rank_band(100), "1-100")
        self.assertEqual(replay.rank_band(500), "101-500")
        self.assertEqual(replay.rank_band(1000), "501-1000")

    def test_publisher_stale_ambiguity_and_source_rejected(self):
        for mutation, counter in (
                (lambda r: r["assets"][0].update(fresh=False), "staleObservation"),
                (lambda r: r["coverage"]["staleAssets"].append("example"), "staleObservation"),
                (lambda r: r["coverage"]["duplicateSymbols"].update(abc=["example", "other"]),
                 "ambiguousIdentity"),
                (lambda r: r["assets"][0]["intervals"]["fiveMinute"].update(source="binance-klines"),
                 "unavailableObservation")):
            with self.subTest(counter=counter):
                records = list(publications(1))
                mutation(records[0][2])
                result = replay.study(records)
                self.assertEqual(result["totals"][counter], 1)
                self.assertEqual(result["totals"]["verifiedObservations"], 0)

    def test_unrelated_duplicate_rank_preserves_lookback_and_outcome(self):
        records = list(publications(warning=True, pump=True))
        for index in (6, 14):
            records[index][2]["coverage"]["duplicateIds"].append("discarded")
        result = replay.study(records)
        self.assertEqual(result["totals"]["ambiguousPublicationRank"], 2)
        self.assertEqual(result["totals"]["verifiedObservations"], len(records))
        self.assertEqual(result["rankBands"]["1-100"]["eligible"], 19)
        self.assertEqual(result["rankBands"]["unknown"]["eligible"], 0)
        self.assertEqual(result["warnings"][0]["commit"], "12")
        self.assertEqual(result["warnings"][0]["status"], "hit")
        self.assertEqual(result["events"][0]["warningCommit"], "12")

    def test_ambiguous_decision_never_scored_or_backfilled(self):
        records = list(publications(warning=True, pump=True))
        records[12][2]["coverage"]["duplicateIds"].append("discarded")
        result = replay.study(records)
        self.assertEqual(result["totals"]["ambiguousPublicationRank"], 1)
        self.assertEqual(result["totals"]["verifiedObservations"], len(records))
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["totals"]["rawMatches"], 0)
        self.assertEqual(result["events"][0]["warningCommit"], None)
        self.assertEqual(result["totals"]["unavailableHistory"], 12)

    def test_bad_rank_does_not_discard_independent_candles(self):
        def missing_rank(row):
            del row["rank"]

        def missing_rank_time(row):
            del row["rankObservedAt"]

        for mutation in (missing_rank, missing_rank_time,
                         lambda row: row.update(rank=0),
                         lambda row: row.update(rankObservedAt=iso(-replay.HOUR)),
                         lambda row: row.update(rankObservedAt=iso(100 * replay.HOUR))):
            with self.subTest(mutation=mutation):
                records = list(publications(warning=True, pump=True))
                for index in (6, 14):
                    mutation(records[index][2]["assets"][0])
                result = replay.study(records)
                self.assertEqual(result["totals"]["unavailableRank"], 2)
                self.assertEqual(result["totals"]["verifiedObservations"], len(records))
                self.assertEqual(result["warnings"][0]["commit"], "12")
                self.assertEqual(result["warnings"][0]["status"], "hit")
                self.assertEqual(result["events"][0]["warningCommit"], "12")

                records = list(publications(warning=True, pump=True))
                mutation(records[12][2]["assets"][0])
                result = replay.study(records)
                self.assertEqual(result["totals"]["unavailableRank"], 1)
                self.assertEqual(result["warnings"], [])
                self.assertEqual(result["totals"]["rawMatches"], 0)
                self.assertEqual(result["totals"]["unavailableHistory"], 12)

    def test_ambiguous_rank_still_rejects_affected_and_untrusted_candles(self):
        def duplicate_row(report):
            report["assets"].append(copy.deepcopy(report["assets"][0]))

        def conflicting_route(report):
            other = copy.deepcopy(report["assets"][0])
            other["id"] = "other"
            report["assets"].append(other)

        def future_candle(report):
            candle = report["assets"][0]["intervals"]["fiveMinute"]
            candle["startAt"] = iso(15 * replay.STEP)
            candle["endAt"] = iso(16 * replay.STEP)

        for mutation, counter in (
                (lambda r: r["coverage"]["duplicateIds"].append("example"), "ambiguousIdentity"),
                (duplicate_row, "ambiguousIdentity"),
                (conflicting_route, "ambiguousIdentity"),
                (lambda r: r["coverage"]["duplicateSymbols"].update(abc=["example", "other"]),
                 "ambiguousIdentity"),
                (lambda r: r["coverage"]["staleAssets"].append("example"), "staleObservation"),
                (lambda r: r["assets"][0].update(fresh=False), "staleObservation"),
                (lambda r: r["assets"][0]["intervals"]["fiveMinute"].update(source="binance-klines"),
                 "unavailableObservation"),
                (future_candle, "unavailableObservation")):
            with self.subTest(counter=counter, mutation=mutation):
                records = list(publications(warning=True, pump=True))
                report = records[14][2]
                report["coverage"]["duplicateIds"].append("discarded")
                mutation(report)
                result = replay.study(records)
                self.assertGreater(result["totals"][counter], 0)
                self.assertEqual(result["warnings"][0]["status"], "unavailable")

    def test_ambiguous_future_candle_cannot_complete_decision_history(self):
        records = list(publications(warning=True, pump=True))
        report = records[11][2]
        report["coverage"]["duplicateIds"].append("discarded")
        candle = report["assets"][0]["intervals"]["fiveMinute"]
        candle["startAt"] = iso(12 * replay.STEP)
        candle["endAt"] = iso(13 * replay.STEP)
        result = replay.study(records)
        self.assertEqual(result["totals"]["unavailableObservation"], 1)
        self.assertEqual(result["warnings"], [])
        self.assertGreater(result["totals"]["unavailableHistory"], 12)

    def test_malformed_duplicate_metadata_fails_closed(self):
        for value in (None, [None], "discarded"):
            with self.subTest(value=value):
                records = list(publications(warning=True, pump=True))
                records[14][2]["coverage"]["duplicateIds"] = value
                result = replay.study(records)
                self.assertEqual(result["totals"]["ambiguousPublicationRank"], 1)
                self.assertEqual(result["warnings"][0]["status"], "unavailable")

    def test_ambiguous_publication_conflicting_bar_invalidates_prior_decision(self):
        records = list(publications(warning=True, pump=True))
        duplicate = copy.deepcopy(records[12])
        duplicate[2]["coverage"]["duplicateIds"].append("discarded")
        duplicate[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 103
        records.insert(13, ("conflict", records[12][1] + 1, duplicate[2]))
        result = replay.study(records)
        self.assertEqual(result["totals"]["conflictingBar"], 1)
        self.assertEqual(result["warnings"][0]["status"], "conflicted")

    def test_independent_candles_survive_unrelated_rank_ambiguity(self):
        records = list(publications(warning=True, pump=True))
        for index in (6, 16):
            records[index][2]["coverage"]["duplicateIds"] = ["unrelated"]
        result = replay.study(records)
        self.assertEqual(result["rankBands"]["unknown"]["rankAmbiguousHistoryBars"], 2)
        self.assertEqual(result["rankBands"]["unknown"]["eligible"], 0)
        self.assertEqual([(w["commit"], w["status"]) for w in result["warnings"]], [("12", "hit")])
        for coverage in ({"duplicateIds": ["example"]}, {"duplicateIds": [None]}):
            with self.subTest(coverage=coverage):
                records[6][2]["coverage"].update(coverage)
                self.assertFalse(replay.study(records)["warnings"])

    def test_clean_duplicate_scores_unranked_bar_once_but_not_conflicts(self):
        for reason in ("ambiguous", "invalid_rank"):
            for conflict in (False, True):
                with self.subTest(reason=reason, conflict=conflict):
                    records = list(publications(warning=True, pump=True))
                    original = records[12]
                    clean_report = copy.deepcopy(original[2])
                    if reason == "ambiguous":
                        original[2]["coverage"]["duplicateIds"].append("unrelated")
                    else:
                        original[2]["assets"][0]["rank"] = None
                    followups = []
                    if conflict:
                        changed = copy.deepcopy(clean_report)
                        changed["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 103
                        followups.append(("conflict", original[1] + 1, changed))
                    followups.extend([
                        ("clean", original[1] + 2, copy.deepcopy(clean_report)),
                        ("repeat", original[1] + 3, copy.deepcopy(clean_report)),
                    ])
                    records[13:13] = followups
                    result = replay.study(records)
                    if conflict:
                        self.assertEqual(result["warnings"], [])
                        self.assertEqual(result["totals"]["rawMatches"], 0)
                        self.assertGreater(result["totals"]["conflictingBar"], 0)
                    else:
                        self.assertEqual([(w["commit"], w["status"]) for w in result["warnings"]],
                                         [("clean", "hit")])
                        self.assertEqual(result["totals"]["eligible"], 20)
                        self.assertEqual(result["totals"]["rawMatches"], 1)
                        self.assertEqual(result["totals"]["duplicateBar"], 2)
                    self.assertEqual(result["totals"]["rankAmbiguousHistoryBars"],
                                     int(reason == "ambiguous"))

    def test_classifier_thresholds_and_route(self):
        bars = [replay.Bar(i * replay.STEP, 100, 100, 10, ("okx", "ABC-USDT"))
                for i in range(1, 13)]
        end = 13 * replay.STEP
        for close, volume, expected in ((102, 20, True), (105, 20, True), (106, 20, False),
                                        (102, 19, False), (100, 20, False)):
            self.assertIs(replay.classify(bars + [replay.Bar(end, 100, close, volume,
                                                            ("okx", "ABC-USDT"))]), expected)
        self.assertIsNone(replay.classify(bars + [replay.Bar(end, 100, 102, 20, ("other",))]))

    def test_immutable_archive_offline(self):
        with self.assertRaises(ValueError):
            list(replay.archive(".", "HEAD", 1))
        with self.assertRaises(ValueError):
            list(replay.archive(".", "a" * 40, 0))
        with patch.object(replay.subprocess, "check_output", return_value=b"") as git:
            with self.assertRaises(ValueError):
                list(replay.archive(".", "a" * 40, 1))
            self.assertEqual(git.call_args.kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")
            self.assertEqual(git.call_args.kwargs["env"]["GIT_ALLOW_PROTOCOL"], "")


if __name__ == "__main__":
    unittest.main()

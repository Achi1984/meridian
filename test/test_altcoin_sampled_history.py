import copy
from datetime import datetime, timezone
import gzip
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[1] / "scripts/research/altcoin_sampled_history.py"
spec = importlib.util.spec_from_file_location("sampled_history", path)
module = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = module
spec.loader.exec_module(module)

STEP = module.STEP
BASE = 1_800_000_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def publication(index=0, rank=300, candidate=True):
    end = BASE + (13 + index) * STEP
    pub = end + 1000
    observed = end + 500
    bars = [[end - STEP * (13 - i), 100.0, 100.0, 10.0] for i in range(13)]
    if candidate:
        bars[-1] = [end - STEP, 100.0, 102.0, 25.0]
    candle = {"startAt": iso(end - STEP), "endAt": iso(end), "openQuote": bars[-1][1],
              "closeQuote": bars[-1][2], "volumeQuote": bars[-1][3],
              "exchange": "okx", "symbol": "XYZ-USDT", "quoteCurrency": "USDT",
              "source": "okx-eea-history-candles"}
    market = {"exchange": "okx", "symbol": "XYZ-USDT", "base": "XYZ", "quote": "USDT",
              "identitySource": "coingecko-okex-bulk", "observedAt": iso(end - 1000)}
    asset = {"id": "xyz", "symbol": "xyz", "rank": rank, "fresh": True,
             "observedAt": iso(end - 1000), "rankObservedAt": iso(end - 1000),
             "intervals": {"status": "available", "market": market,
                           "fiveMinute": candle, "observedAt": iso(observed)}}
    report = {"observedAt": iso(observed), "publicationSlotMs": end,
              "coverage": {"duplicateIds": [], "duplicateSymbols": {}, "staleAssets": []},
              "assets": [asset]}
    state = {"updatedAt": iso(observed), "publicationSlotMs": end,
             "observations": {"pilotAttemptId": "xyz", "pilotAttemptSlotMs": end,
                              "series": {"xyz": {"exchange": "okx", "symbol": "XYZ-USDT",
                                                  "quote": "USDT", "bars": bars}}}}
    return (f"{index:040x}", pub, report, state)


class SampledHistoryTest(unittest.TestCase):
    def test_first_sample_and_auditable_time(self):
        sha, pub, report, state = publication()
        result = module.study([(sha, pub, report, state)])
        c = result["rankBands"]["101-1000"]
        self.assertEqual((c["eligible"], c["warnings"]), (1, 1))
        record = result["decisionRecords"][0]
        self.assertEqual(record["published"], pub)
        self.assertEqual(record["candleEndMs"], pub - 1000)
        self.assertEqual(record["state"], sha + ":spot-discovery-state.json.gz")
        self.assertTrue(record["rawMatch"])

    def test_lower_rank_boundaries_and_aggregate(self):
        for rank, band in ((101, "101-500"), (500, "101-500"),
                           (501, "501-1000"), (1000, "501-1000")):
            with self.subTest(rank=rank):
                result = module.study([publication(rank=rank)])
                self.assertEqual(result["lowerRankBands"][band]["eligible"], 1)
                self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 1)
                self.assertEqual(sum(b["eligible"] for b in result["lowerRankBands"].values()), 1)

    def test_independent_later_reports_can_score_without_another_sampling_attempt(self):
        first = publication()
        later = []
        for index in range(1, 14):
            sha, published, report, state = publication(index, candidate=False)
            if index == 1:
                report["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 113
            if index % 2:
                state = None
            else:
                state["observations"]["pilotAttemptId"] = "elsewhere"
            later.append((sha, published, report, state))
        result = module.study([first, *later])
        self.assertEqual(result["lowerRankBands"]["101-500"]["eligible"], 1)
        self.assertEqual(result["warnings"][0]["outcomeStatus"], "hit")
        self.assertEqual(result["events"][0]["onsetEvidenceCommit"], later[0][0])

    def test_unsampled_cache_cannot_decide(self):
        sha, pub, r, s = publication()
        s["observations"]["pilotAttemptId"] = "other"
        result = module.study([(sha, pub, r, s)])
        self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 0)
        self.assertEqual(result["rankBands"]["101-1000"]["notSampled"], 1)

    def test_unsampled_without_candle_is_counted_separately(self):
        sha, pub, r, s = publication()
        s["observations"]["pilotAttemptId"] = "other"
        r["assets"][0]["intervals"] = {"market": None, "fiveMinute": None,
                                       "status": "unavailable", "reason": "pilot_capacity"}
        counts = module.study([(sha, pub, r, s)])["rankBands"]["101-1000"]
        self.assertEqual((counts["notSampled"], counts["insufficientEvidence"], counts["eligible"]),
                         (1, 1, 0))
        s["observations"]["pilotAttemptId"] = "xyz"
        counts = module.study([(sha, pub, r, s)])["rankBands"]["101-1000"]
        self.assertEqual((counts["notSampled"], counts["insufficientEvidence"], counts["eligible"]),
                         (0, 1, 0))
        r["coverage"]["staleAssets"] = ["xyz"]
        s["observations"]["pilotAttemptId"] = "other"
        counts = module.study([(sha, pub, r, s)])["rankBands"]["101-1000"]
        self.assertEqual(counts["notSampled"], 0)

    def test_mismatch_and_missing_data(self):
        for mutate in (
            lambda r, s: s["observations"]["series"]["xyz"]["bars"][-1].__setitem__(2, 101),
            lambda r, s: s["observations"]["series"]["xyz"].__setitem__("symbol", "OTHER-USDT"),
            lambda r, s: s.__setitem__("publicationSlotMs", 0),
            lambda r, s: s["observations"]["series"].clear(),
            lambda r, s: r["coverage"].pop("staleAssets"),
        ):
            sha, pub, r, s = publication()
            mutate(r, s)
            self.assertEqual(module.study([(sha, pub, r, s)])["rankBands"]["101-1000"]["eligible"], 0)

    def test_future_duplicate_gap_and_zero_volume(self):
        for mutate in (
            lambda rows: rows.append([rows[-1][0] + STEP, 100, 100, 10]),
            lambda rows: rows.insert(-1, copy.deepcopy(rows[-2])),
            lambda rows: rows.pop(-4),
            lambda rows: rows[-4].__setitem__(3, 0),
        ):
            sha, pub, r, s = publication()
            mutate(s["observations"]["series"]["xyz"]["bars"])
            result = module.study([(sha, pub, r, s)])
            self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 0)
        sha, pub, r, s = publication()
        rows = s["observations"]["series"]["xyz"]["bars"]
        rows.insert(0, [rows[0][0] - STEP, 100, 100, 0])
        self.assertEqual(module.study([(sha, pub, r, s)])["rankBands"]["101-1000"]["eligible"], 1)

    def test_duplicate_rank_and_identity_are_unknown(self):
        sha, pub, r, s = publication()
        other = copy.deepcopy(r["assets"][0])
        other["id"] = "other"
        other["symbol"] = "abc"
        other["intervals"]["market"]["symbol"] = "ABC-USDT"
        r["assets"].append(other)
        result = module.study([(sha, pub, r, s)])
        self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 0)
        self.assertEqual(result["rankBands"]["unknown"]["rankUnknown"], 2)

    def test_backfill_cannot_change_prior_decision(self):
        first = publication(candidate=False)
        first[3]["observations"]["series"]["xyz"]["bars"] = first[3]["observations"]["series"]["xyz"]["bars"][-1:]
        second = publication(1)
        result = module.study([first, second])
        self.assertFalse(result["decisionRecords"][0]["classifierEligible"])
        self.assertTrue(result["decisionRecords"][1]["warning"])
        self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 1)

    def test_cooldown_dedup_and_route_change(self):
        first = publication()
        first[3]["observations"]["series"]["xyz"]["bars"][-1][2] = 100.5
        first[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 100.5
        duplicate = copy.deepcopy(first)
        duplicate = ("duplicate", first[1] + 1, duplicate[2], duplicate[3])
        second = publication(1)
        second[3]["observations"]["series"]["xyz"]["bars"][-2] = copy.deepcopy(
            first[3]["observations"]["series"]["xyz"]["bars"][-1])
        result = module.study([first, duplicate, second])
        self.assertEqual(result["rankBands"]["101-1000"]["duplicateBar"], 1)
        self.assertEqual(result["rankBands"]["101-1000"]["rawMatches"], 2)
        self.assertEqual(result["rankBands"]["101-1000"]["warnings"], 1)
        # A series on a previous route cannot be substituted.
        second[3]["observations"]["series"]["xyz"]["exchange"] = "binance"
        self.assertEqual(module.study([first, second])["rankBands"]["101-1000"]["eligible"], 1)

    def test_later_independent_bars_and_lead(self):
        first = publication()
        later = []
        for i in range(1, 14):
            item = publication(i, candidate=False)
            rows = item[3]["observations"]["series"]["xyz"]["bars"]
            if i == 1:
                rows[-1][2] = 113.0
                item[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 113.0
            later.append(item)
        # Retained later history can contradict a prior independently published bar.
        # Use a one-bar cache for later observations to avoid synthetic contradictions.
        for item in later:
            item[3]["observations"]["series"]["xyz"]["bars"] = item[3]["observations"]["series"]["xyz"]["bars"][-1:]
        result = module.study([first] + later)
        event = result["events"][0]
        self.assertEqual(event["onsetEvidenceCommit"], later[0][0])
        self.assertEqual(event["onsetEvidencePublicationMs"], later[0][1])
        self.assertEqual(event["evidenceAvailabilityLeadMs"], later[0][1] - first[1])
        self.assertEqual(event["barTimeLeadMs"], STEP - 1000)
        self.assertEqual(result["rankBands"]["101-1000"]["missedEvents"], 0)

    def test_overlapping_full_horizons_form_one_event(self):
        first = publication()
        later = [publication(i, candidate=False) for i in range(1, 15)]
        for item in later:
            series = item[3]["observations"]["series"]["xyz"]["bars"]
            series[:] = series[-1:]
        for i in (0, 2):
            later[i][3]["observations"]["series"]["xyz"]["bars"][-1][2] = 113
            later[i][2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 113
        second = publication(2)
        second_rows = second[3]["observations"]["series"]["xyz"]["bars"]
        second_rows[-3] = copy.deepcopy(first[3]["observations"]["series"]["xyz"]["bars"][-1])
        second_rows[-2] = copy.deepcopy(later[0][3]["observations"]["series"]["xyz"]["bars"][-1])
        later[1] = second
        with patch.object(module, "classify", side_effect=lambda bars: True if len(bars) == 13 else None):
            result = module.study([first] + later)
        events = result["events"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["positiveWindows"], 2)
        self.assertEqual(events[0]["warningCommit"], first[0])
        self.assertEqual(result["rankBands"]["101-1000"]["missedEvents"], 0)

    def test_cached_conflict_preserves_warning_but_invalidates_label(self):
        first, later = publication(), publication(1)
        rows = later[3]["observations"]["series"]["xyz"]["bars"]
        rows[-2][2] = 101
        result = module.study([first, later])
        self.assertGreater(result["conflictingHistoricalBars"], 0)
        self.assertTrue(result["decisionRecords"][0]["warning"])
        self.assertEqual(result["decisionRecords"][0]["outcomeStatus"], "conflicted")
        self.assertEqual(result["decisionRecords"][1]["decisionStatus"], "insufficient_evidence")

    def test_rank_freshness_mapping_and_future_report(self):
        for mutate in (
            lambda r, s: r["assets"][0].__setitem__("rankObservedAt", iso(BASE)),
            lambda r, s: r["assets"][0]["intervals"]["market"].__setitem__("observedAt", iso(BASE - 73 * module.HOUR)),
            lambda r, s: r.__setitem__("observedAt", iso(BASE + 14 * STEP)),
            lambda r, s: r["coverage"].__setitem__("duplicateRanks", [300]),
        ):
            sha, pub, r, s = publication()
            mutate(r, s)
            result = module.study([(sha, pub, r, s)])
            self.assertEqual(sum(v["eligible"] for v in result["rankBands"].values()), 0)

    def test_missing_state_and_bounded_gzip(self):
        sha, pub, report, state = publication()
        result = module.study([(sha, pub, report, None)])
        self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 0)
        report_bytes = json.dumps(report).encode()
        def fake_git(command, env):
            if "log" in command:
                return (sha + " " + str(pub // 1000) + "\n").encode()
            if "diff-tree" in command:
                return b"spot-discovery.json\n"
            if "show" in command:
                return report_bytes
            raise AssertionError(command)
        with patch.object(module.subprocess, "check_output", side_effect=fake_git):
            archived = list(module.archive(".", "a" * 40, 1))
        self.assertIsNone(archived[0][3])
        def missing_blob(command, env):
            if "diff-tree" in command:
                return b"spot-discovery.json\nspot-discovery-state.json.gz\n"
            if "show" in command and command[-1].endswith(".gz"):
                raise module.subprocess.CalledProcessError(1, command)
            return fake_git(command, env)
        with patch.object(module.subprocess, "check_output", side_effect=missing_blob):
            self.assertIsNone(list(module.archive(".", "a" * 40, 1))[0][3])
        with patch.object(module, "MAX_STATE_BYTES", 10):
            with self.assertRaises(ValueError):
                module.unpack_state(gzip.compress(b"x" * 11))

    def test_missed_event_false_alarm_and_unknown(self):
        def later_sequence(hit=False, switched=False, omit=None):
            items = []
            for i in range(1, 13):
                if i == omit:
                    continue
                item = publication(i, candidate=False)
                rows = item[3]["observations"]["series"]["xyz"]["bars"]
                rows[:] = rows[-1:]
                if hit and i == 1:
                    rows[-1][2] = 111
                    item[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 111
                if switched and i == 1:
                    market = item[2]["assets"][0]["intervals"]["market"]
                    market.update(exchange="binance", symbol="XYZUSDT", identitySource="coingecko-binance-ticker")
                    candle = item[2]["assets"][0]["intervals"]["fiveMinute"]
                    candle.update(exchange="binance", symbol="XYZUSDT", source="binance-klines")
                    item[3]["observations"]["series"]["xyz"].update(exchange="binance", symbol="XYZUSDT")
                items.append(item)
            return items
        missed = module.study([publication(candidate=False)] + later_sequence(hit=True))
        self.assertEqual(missed["rankBands"]["101-1000"]["missedEvents"], 1)
        self.assertIsNone(missed["events"][0]["warningCommit"])
        false_alarm = module.study([publication()] + later_sequence())
        self.assertEqual(false_alarm["rankBands"]["101-1000"]["falseAlarms"], 1)
        unavailable = module.study([publication()] + later_sequence(omit=1))
        self.assertEqual(unavailable["rankBands"]["101-1000"]["warningsUnscored"], 1)
        self.assertEqual(unavailable["rankBands"]["101-1000"]["missedEvents"], 0)
        switched = module.study([publication()] + later_sequence(hit=True, switched=True))
        self.assertEqual(switched["rankBands"]["101-1000"]["warningsUnscored"], 1)
        self.assertEqual(switched["rankBands"]["101-1000"]["events"], 0)

    def test_cooldown_expiry_and_backfilled_outcome(self):
        first, later = publication(), publication(12)
        first[3]["observations"]["series"]["xyz"]["bars"][-1][2] = 100.5
        first[2]["assets"][0]["intervals"]["fiveMinute"]["closeQuote"] = 100.5
        later[3]["observations"]["series"]["xyz"]["bars"][0] = copy.deepcopy(
            first[3]["observations"]["series"]["xyz"]["bars"][-1])
        result = module.study([first, later])
        self.assertEqual(result["rankBands"]["101-1000"]["warnings"], 2)
        # A later retained history is not separately published outcome evidence.
        self.assertEqual(result["decisionRecords"][0]["outcomeStatus"], "unavailable")

    def test_out_of_order_sample_cannot_backdate_decision(self):
        later = publication(1)
        older = publication()
        older = (older[0], later[1] + 1, older[2], older[3])
        result = module.study([later, older])
        self.assertEqual(result["rankBands"]["101-1000"]["eligible"], 1)
        self.assertEqual(result["decisionRecords"][0]["reason"], "older_than_prior_observation")


if __name__ == "__main__":
    unittest.main()

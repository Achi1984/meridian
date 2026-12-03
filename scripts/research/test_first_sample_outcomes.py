import copy
from datetime import datetime, timezone
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_sample_outcomes as outcomes
from altcoin_sampled_history import HOUR, STEP

BASE = 1_800_000_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def publication(index, close=100.0, route=("okx", "XYZ-USDT"), cached=()):
    end = BASE + (13 + index) * STEP
    observed, published = end + 500, end + 1000
    bars = [[end - STEP * (13 - i), 100.0, 100.0, 10.0] for i in range(13)]
    bars[-1] = [end - STEP, 100.0, close, 25.0]
    exchange, pair = route
    source = "okx-eea-history-candles" if exchange == "okx" else "binance-klines"
    identity_source = "coingecko-okex-bulk" if exchange == "okx" else "coingecko-binance-ticker"
    candle = {"startAt": iso(end - STEP), "endAt": iso(end), "openQuote": 100.0,
              "closeQuote": close, "volumeQuote": 25.0, "exchange": exchange,
              "symbol": pair, "quoteCurrency": "USDT", "source": source}
    market = {"exchange": exchange, "symbol": pair, "base": "XYZ", "quote": "USDT",
              "identitySource": identity_source, "observedAt": iso(end - 1000)}
    asset = {"id": "xyz", "symbol": "xyz", "rank": 300, "fresh": True,
             "observedAt": iso(end - 1000), "rankObservedAt": iso(end - 1000),
             "intervals": {"status": "available", "market": market,
                           "fiveMinute": candle, "observedAt": iso(observed)}}
    report = {"observedAt": iso(observed), "publicationSlotMs": end,
              "coverage": {"duplicateIds": [], "duplicateRanks": [],
                           "duplicateSymbols": {}, "staleAssets": []},
              "assets": [asset]}
    series = {"exchange": exchange, "symbol": pair, "quote": "USDT", "bars": bars}
    state = {"updatedAt": iso(observed), "publicationSlotMs": end,
             "observations": {"pilotAttemptId": "xyz", "pilotAttemptSlotMs": end,
                              "series": {"xyz": series}},
             outcomes.STATE_KEY: {"barEvidence": copy.deepcopy(list(cached))}}
    artifact = {"protocol": "sampled-first-sample-v1", "mode": "observe_only",
                "observedAt": iso(observed), "assessment": {}}
    return (f"{index + 1:040x}", published, artifact, report, state)


def assessment(origin, raw_match):
    commit, published, artifact, _, _ = origin
    end = BASE + (13 + int(commit, 16) - 1) * STEP
    if raw_match:
        asset = origin[3]["assets"][0]
        asset["intervals"]["fiveMinute"]["closeQuote"] = 102.0
        asset["intervals"]["fiveMinute"]["volumeQuote"] = 25.0
        origin[4]["observations"]["series"]["xyz"]["bars"][-1][2] = 102.0
    artifact["assessment"] = {
        "status": "provisional" if raw_match else "no_match",
        "assetIdentity": {"id": "xyz", "symbol": "xyz"},
        "rank": 300, "rankObservedAt": origin[3]["assets"][0]["rankObservedAt"],
        "rankBand": "101-500", "route": {"exchange": "okx", "symbol": "XYZ-USDT"},
        "barEndMs": end, "decision": {"status": "candidate" if raw_match else "no_match",
                                      "rawMatch": raw_match},
    }


def finalize(origin, final_status):
    later = publication(1)
    _, _, artifact, _, _ = later
    origin_assessment = origin[2]["assessment"]
    later[4]["observations"]["series"]["xyz"]["bars"][-2] = copy.deepcopy(
        origin[4]["observations"]["series"]["xyz"]["bars"][-1])
    artifact["previousAssessment"] = {
        "status": final_status,
        "assetIdentity": origin_assessment["assetIdentity"],
        "rank": 300, "rankObservedAt": origin_assessment["rankObservedAt"],
        "rankBand": "101-500", "route": origin_assessment["route"],
        "barEndMs": origin_assessment["barEndMs"],
        "firstAvailable": {"commit": origin[0], "availableAtMs": origin[1],
                           "observedAtMs": outcomes.millis(origin[2]["observedAt"])},
        "receiptCheckedAtMs": outcomes.millis(artifact["observedAt"]),
        "decision": {"status": "candidate" if origin_assessment["decision"]["rawMatch"]
                     else "no_match",
                     "rawMatch": origin_assessment["decision"]["rawMatch"]},
    }
    return later


def add_future(origin, count=12, hit_at=None):
    publications = [origin]
    for offset in range(1, count + 1):
        close = 111.0 if hit_at == offset else 100.0
        publications.append(publication(offset, close=close))
    return publications


def with_publication_time(item, published):
    return item[0], published, item[2], item[3], item[4]


class FirstSampleOutcomesTest(unittest.TestCase):
    def test_publication_clock_and_strict_subsequent_closes(self):
        origin = publication(0, close=100.0)
        assessment(origin, False)
        finalized = finalize(origin, "no_match")
        # A close aligned with the screening clock but not after the Git publication is excluded.
        data = add_future(origin, count=12, hit_at=1)
        data[1][2]["previousAssessment"] = finalized[2]["previousAssessment"]
        result = outcomes.study(data)
        row = result["assessments"][0]
        self.assertEqual(row["screeningAtMs"], outcomes.millis(origin[2]["observedAt"]))
        self.assertEqual(row["publicationAtMs"], origin[1])
        self.assertEqual(row["confirmationAtMs"], outcomes.millis(finalized[2]["observedAt"]))
        self.assertEqual(row["outcomeWindow"]["firstCloseMs"], (origin[1] // STEP + 1) * STEP)
        self.assertEqual(row["outcomeStatus"], "hit")
        self.assertFalse(result["coverage"]["overlappingWindowsAreIndependentEvents"])

    def test_only_confirmed_warnings_and_genuine_no_match_controls_score(self):
        warning = publication(0)
        assessment(warning, True)
        unresolved = publication(0)
        assessment(unresolved, True)
        finalized = finalize(warning, "confirmed")
        cooldown = finalize(unresolved, "cooldown")
        result = outcomes.study([warning, finalized, cooldown])
        self.assertEqual([row["kind"] for row in result["assessments"]], ["confirmed_warning"])
        self.assertEqual(result["rankBands"]["101-500"]["confirmedWarnings"], 1)
        self.assertEqual(result["rankBands"]["101-500"]["controls"], 0)

    def test_mature_gap_is_incomplete_but_unmatured_gap_is_immature(self):
        origin = publication(0)
        assessment(origin, False)
        finalized = finalize(origin, "no_match")
        one_close = with_publication_time(publication(1), origin[1] + STEP)
        mature_cutoff = with_publication_time(publication(13), origin[1] + HOUR + 1000)
        immature = outcomes.study([origin, finalized, one_close])["assessments"][0]
        mature = outcomes.study([origin, finalized, mature_cutoff])["assessments"][0]
        self.assertEqual(immature["outcomeStatus"], "immature")
        self.assertEqual(mature["outcomeStatus"], "incomplete")

    def test_wrong_route_does_not_supply_outcome_closes(self):
        origin = publication(0)
        assessment(origin, False)
        finalized = finalize(origin, "no_match")
        wrong_route = publication(1, route=("binance", "XYZUSDT"))
        wrong_route[2]["previousAssessment"] = finalized[2]["previousAssessment"]
        mature_cutoff = with_publication_time(
            publication(13, route=("binance", "XYZUSDT")), origin[1] + HOUR + 1000)
        row = outcomes.study([origin, wrong_route, mature_cutoff])["assessments"][0]
        self.assertEqual(row["outcomeStatus"], "incomplete")
        self.assertEqual(row["directCoverage"]["observedCloses"], 0)

    def test_complete_mature_window_is_a_miss_and_conflicting_republication_is_separate(self):
        origin = publication(0)
        assessment(origin, False)
        finalized = finalize(origin, "no_match")
        complete = add_future(origin, count=12)
        complete[1][2]["previousAssessment"] = finalized[2]["previousAssessment"]
        complete.append(publication(13))
        miss = outcomes.study(complete)["assessments"][0]
        self.assertEqual(miss["outcomeStatus"], "miss")
        self.assertEqual(miss["directCoverage"]["observedCloses"], 12)

        conflict = add_future(origin, count=1, hit_at=1)
        conflict[1][2]["previousAssessment"] = finalized[2]["previousAssessment"]
        duplicate = publication(2, close=113.0)
        duplicate_end = (origin[1] // STEP + 1) * STEP
        candle = duplicate[3]["assets"][0]["intervals"]["fiveMinute"]
        candle["startAt"], candle["endAt"], candle["closeQuote"] = (
            iso(duplicate_end - STEP), iso(duplicate_end), 113.0)
        conflict.append(duplicate)
        self.assertEqual(outcomes.study(conflict)["assessments"][0]["outcomeStatus"], "conflicted")

    def test_cached_backfill_is_separate_and_never_resolves_primary_window(self):
        origin = publication(0)
        assessment(origin, False)
        finalized = finalize(origin, "no_match")
        mature = publication(13)
        first = (origin[1] // STEP + 1) * STEP
        # These 12 prior closes only become available in this later refresh.
        rows = mature[4]["observations"]["series"]["xyz"]["bars"]
        for n in range(12):
            rows[n] = [first + (n - 1) * STEP, 100.0, 112.0 if n == 1 else 100.0, 25.0]
        row = outcomes.study([origin, finalized, mature])["assessments"][0]
        self.assertEqual(row["outcomeStatus"], "incomplete")
        self.assertEqual(row["delayedResearchEvidence"]["status"], "hit")
        self.assertEqual(row["delayedResearchEvidence"]["label"], "delayed_cached_research_only")
        self.assertEqual(row["delayedResearchEvidence"]["firstCompleteEvidence"]["commit"], mature[0])


if __name__ == "__main__":
    unittest.main()

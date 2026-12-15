from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "scripts/research"
sys.path.insert(0, str(RESEARCH))
spec = importlib.util.spec_from_file_location(
    "altcoin_post_surge", RESEARCH / "altcoin_post_surge.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

STEP = module.frozen.STEP
BASE = 1_800_000_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def publication(index, closes, ident="example-coin", commit=None):
    end = BASE + index * STEP
    observed = end + 500
    published = end + 1000
    bars = [
        [BASE + (i - 1) * STEP, closes[i], closes[i], 10]
        for i in range(index - 12, index + 1)
    ]
    symbol, pair = "EXAMPLE", "EXAMPLE-USDT"
    asset = {
        "id": ident, "symbol": symbol.lower(), "rank": 42, "fresh": True,
        "observedAt": iso(end - 1000), "rankObservedAt": iso(end - 1000),
        "intervals": {
            "status": "available",
            "market": {
                "exchange": "okx", "symbol": pair, "base": symbol,
                "quote": "USDT", "identitySource": "coingecko-okex-bulk",
                "observedAt": iso(end - 1000),
            },
            "fiveMinute": {
                "startAt": iso(end - STEP), "endAt": iso(end),
                "openQuote": closes[index], "closeQuote": closes[index],
                "volumeQuote": 10, "exchange": "okx", "symbol": pair,
                "quoteCurrency": "USDT", "source": "okx-eea-history-candles",
            },
            "observedAt": iso(observed),
        },
    }
    report = {
        "observedAt": iso(observed), "publicationSlotMs": end,
        "coverage": {
            "duplicateIds": [], "duplicateRanks": [],
            "duplicateSymbols": {}, "staleAssets": [],
        },
        "assets": [asset],
    }
    state = {
        "updatedAt": iso(observed), "publicationSlotMs": end,
        "observations": {
            "series": {
                ident: {"exchange": "okx", "symbol": pair, "quote": "USDT", "bars": bars},
            },
        },
    }
    return commit or f"{index:040x}", published, report, state


def publications(closes, start=12, end=None, missing=()):
    end = max(closes) if end is None else end
    return [publication(index, closes) for index in range(start, end + 1)
            if index not in missing]


class PostSurgePathTest(unittest.TestCase):
    def test_continued_rally_has_complete_positive_path_and_first_touch(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 110 + index - 12 for index in range(13, 25)})
        result = module.study(publications(closes))
        event, = result["events"]
        self.assertEqual(event["baselineCloseEndMs"], BASE)
        self.assertEqual(event["baselineReturnPct"], 10)
        self.assertEqual(event["venue"], "okx")
        self.assertEqual(event["rankObservedAt"], iso(BASE + 12 * STEP - 1000))
        self.assertEqual(event["baselineAvailability"]["commit"], event["commit"])
        self.assertTrue(event["leftBoundaryAmbiguous"])
        self.assertEqual(event["oneHour"]["status"], "complete")
        self.assertEqual(event["oneHour"]["firstTouch"], "continuation_+5%")
        self.assertAlmostEqual(event["oneHour"]["returnPctAtHorizon"], 12 / 110 * 100)
        self.assertEqual(event["fourHours"]["status"], "immature")
        self.assertEqual(event["fourHours"]["firstTouch"], "continuation_+5%")

    def test_reversal_is_separate_from_continuation_and_records_availability(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 110 - 2 * (index - 12) for index in range(13, 25)})
        event, = module.study(publications(closes))["events"]
        self.assertEqual(event["oneHour"]["firstTouch"], "reversal_-5%")
        self.assertLess(event["oneHour"]["returnPctAtHorizon"], 0)
        self.assertEqual(
            event["oneHour"]["availability"][-1]["availableAtMs"],
            event["availableAtMs"] + STEP * 12,
        )

    def test_complete_flat_path_is_neither(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 110 for index in range(13, 25)})
        event, = module.study(publications(closes))["events"]
        path = event["oneHour"]
        self.assertEqual(path["status"], "complete")
        self.assertEqual(path["firstTouch"], "neither")
        self.assertEqual(path["firstTouchStatus"], "complete_without_touch")
        self.assertEqual(path["returnPctAtHorizon"], 0)

    def test_missing_future_close_stays_incomplete_not_neither(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 110 for index in range(13, 25)})
        closes[15] = 90
        result = module.study(publications(closes, missing={14}))
        event, = result["events"]
        path = event["oneHour"]
        self.assertEqual(path["status"], "incomplete")
        self.assertEqual(path["missingCloseEndsMs"], [BASE + 14 * STEP])
        self.assertIsNone(path["firstTouch"])
        self.assertEqual(path["firstTouchStatus"], "unknown_before_first_touch")
        self.assertIsNone(path["returnPctAtHorizon"])

    def test_conflicting_cached_future_close_is_not_scored(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 110 for index in range(13, 25)})
        rows = publications(closes)
        later = list(rows[2])
        state = later[3]
        state["observations"]["series"]["example-coin"]["bars"][-2][2] = 99
        later[3] = state
        rows[2] = tuple(later)
        event, = module.study(rows)["events"]
        self.assertEqual(event["oneHour"]["status"], "conflicted")
        self.assertIsNone(event["oneHour"]["returnPctAtHorizon"])
        self.assertEqual(event["oneHour"]["firstTouchStatus"], "conflicted")

    def test_duplicate_publication_and_overlapping_baselines_do_not_repeat_event(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        duplicate = publication(12, closes, commit="f" * 40)
        rows = [publication(12, closes), duplicate]
        result = module.study(rows)
        self.assertEqual(len(result["events"]), 1)
        self.assertEqual(result["coverage"]["duplicateOrOverlappingBarPublications"], 1)

    def test_rearm_requires_twelve_consecutive_below_trigger_closes(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 100.5 for index in range(13, 25)})
        closes[25] = 111
        result = module.study(publications(closes, end=25))
        self.assertEqual(len(result["events"]), 2)
        self.assertTrue(result["events"][0]["leftBoundaryAmbiguous"])
        self.assertFalse(result["events"][1]["leftBoundaryAmbiguous"])
        self.assertEqual(result["events"][1]["baselineClose"], 100.5)

    def test_eleven_below_trigger_closes_do_not_rearm(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        closes.update({index: 100.5 for index in range(13, 24)})
        closes[24] = 111
        self.assertEqual(len(module.study(publications(closes, end=24))["events"]), 1)

    def test_late_current_candle_is_counted_unknown_not_backdated(self):
        closes = {index: 100 for index in range(14)}
        closes[12] = 100
        closes[13] = 120
        rows = [publication(12, closes), publication(13, closes)]
        late = list(rows[-1])
        late[1] += 3 * STEP
        rows[-1] = tuple(late)
        result = module.study(rows)
        self.assertEqual(result["events"], [])
        self.assertEqual(result["coverage"]["unknown_late_current_bar"], 1)

    def test_development_example_is_separated_from_independent_assets(self):
        closes = {index: 100 for index in range(13)}
        closes[12] = 110
        event, = module.study([publication(12, closes, ident="algorand")])["events"]
        self.assertEqual(event["cohort"], "known_development_example")

    def test_rank_uncertainty_consumes_first_witness_and_future_needs_only_price(self):
        closes = {index: 100 for index in range(13)}
        closes.update({index: 111 for index in range(12, 25)})
        rows = publications(closes)
        rows[0][2]["coverage"]["duplicateIds"] = ["unrelated-archived-id"]
        for _, _, report, _ in rows[2:]:
            report["assets"][0]["rank"] = 101
        rows[3] = (*rows[3][:3], None)
        report = module.study(rows)
        event, = report["events"]
        self.assertEqual(event["commit"], rows[0][0])
        self.assertEqual(event["rankStatus"], "reported_uncertified")
        self.assertEqual(report["cohorts"]["independentAssets"]["events"], 0)
        self.assertEqual(event["oneHour"]["observedCloses"], 12)
        self.assertEqual(event["oneHour"]["status"], "complete")

    def test_delayed_publication_always_requires_twelve_or_forty_eight_future_closes(self):
        closes = {index: 100 for index in range(62)}
        closes[12] = 110
        rows = publications(closes)
        first = rows[0]
        rows = [(first[0], first[1] + STEP, *first[2:]), *rows[2:]]
        event, = module.study(rows)["events"]
        self.assertEqual(event["oneHour"]["expectedCloses"], 12)
        self.assertEqual(event["fourHours"]["expectedCloses"], 48)
        self.assertEqual(event["oneHour"]["detectionCloseHorizonEndMs"],
                         event["detectionCloseEndMs"] + STEP * 12)
        self.assertEqual(event["fourHours"]["status"], "complete")
        self.assertEqual(event["oneHour"]["availability"][0]["commit"], rows[1][0])
        self.assertEqual(event["fourHours"]["completeAvailableCommit"], rows[-1][0])
        self.assertEqual(event["fourHours"]["windowEndMs"], rows[0][1] + STEP * 48)

    def test_later_contradiction_retains_point_in_time_detection(self):
        closes = {index: 100 for index in range(26)}
        closes[12] = 110
        rows = publications(closes)
        rows[1][3]["observations"]["series"]["example-coin"]["bars"][-2][2] = 108
        event, = module.study(rows)["events"]
        self.assertEqual(event["commit"], rows[0][0])
        self.assertEqual(event["oneHour"]["status"], "conflicted")
        self.assertIsNone(event["oneHour"]["firstTouch"])
        self.assertIsNone(event["oneHour"]["maxRisePctObservedSoFar"])

    def test_zero_volume_breaks_detection_history(self):
        closes = {index: 100 for index in range(13)}
        closes.update({11: 108, 12: 111})
        origin = publication(12, closes)
        origin[3]["observations"]["series"]["example-coin"]["bars"][-3][3] = 0
        self.assertEqual(module.study([origin])["events"], [])

    def test_previously_published_direct_closes_can_prove_rise_without_state_backfill(self):
        closes = {index: 100 for index in range(25)}
        closes[14] = 111
        rows = [(*publication(index, closes)[:3], None) for index in (12, 13, 14)]
        event, = module.study(rows)["events"]
        self.assertEqual(event["commit"], rows[-1][0])
        self.assertEqual([v["commit"] for v in event["qualifyingEvidence"]], [r[0] for r in rows])

    def test_scoped_rank_certification_requires_complete_manifest(self):
        from test_altcoin_sustained_momentum import add_rank_conflict_manifest, make_publication
        row = add_rank_conflict_manifest(make_publication())
        xyz = next(a for a in row[2]["assets"] if a["id"] == "xyz")
        xyz["intervals"]["fiveMinute"]["closeQuote"] = 111
        row[3]["observations"]["series"]["xyz"]["bars"][-1][2] = 111
        self.assertEqual(module.study([row])["events"][0]["rankStatus"], "certified")
        row[2]["coverage"]["conflictManifest"]["complete"] = False
        self.assertEqual(module.study([row])["events"][0]["rankStatus"], "reported_uncertified")


if __name__ == "__main__":
    unittest.main()

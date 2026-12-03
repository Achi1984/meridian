import copy
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "scripts/research"
sys.path.insert(0, str(RESEARCH))
spec = importlib.util.spec_from_file_location(
    "sustained_momentum", RESEARCH / "altcoin_sustained_momentum.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
frozen = module.frozen

STEP = frozen.STEP
BASE = 1_800_000_000_000


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")


def bar_series(symbol, closes, volumes, exchange="okx"):
    pair = symbol + "-USDT"
    market = (exchange, pair, symbol, "USDT")
    return [
        frozen.Bar(BASE + (index + 1) * STEP, closes[index], closes[index],
                   volumes[index], market)
        for index in range(13)
    ]


def qualifying_bars():
    alt_closes = [100, 100, 100, 100, 100, 100, 100,
                  100.7, 101.4, 101.2, 101.5, 101, 102]
    btc_closes = [100] * 7 + [100.1, 100.3, 100.5, 100.7, 100.9, 101]
    alt_volumes = [0, 10, 10, 10, 10, 10, 10, 10, 10, 10, 13, 13, 30]
    btc_volumes = [100] * 13
    return (bar_series("XYZ", alt_closes, alt_volumes),
            bar_series("BTC", btc_closes, btc_volumes))


def make_publication(index=0):
    end = BASE + (13 + index) * STEP
    observed = end + 500
    published = end + 1000
    alt_closes = [100, 100, 100, 100, 100, 100, 100,
                  100.7, 101.4, 101.2, 101.5, 101, 102]
    btc_closes = [100] * 7 + [100.1, 100.3, 100.5, 100.7, 100.9, 101]
    alt_volumes = [10] * 10 + [13, 13, 30]
    btc_volumes = [100] * 13

    def build_asset(ident, symbol, rank, closes, volumes):
        candle = {
            "startAt": iso(end - STEP), "endAt": iso(end),
            "openQuote": 100, "closeQuote": closes[-1],
            "volumeQuote": volumes[-1], "exchange": "okx",
            "symbol": symbol + "-USDT", "quoteCurrency": "USDT",
            "source": "okx-eea-history-candles"
        }
        market = {
            "exchange": "okx", "symbol": symbol + "-USDT", "base": symbol,
            "quote": "USDT", "identitySource": "coingecko-okex-bulk",
            "observedAt": iso(end - 1000)
        }
        return {
            "id": ident, "symbol": symbol.lower(), "rank": rank, "fresh": True,
            "observedAt": iso(end - 1000), "rankObservedAt": iso(end - 1000),
            "intervals": {
                "status": "available", "market": market,
                "fiveMinute": candle, "observedAt": iso(observed)
            }
        }

    alt_rows = [[end - STEP * (13 - i), 100, alt_closes[i], alt_volumes[i]]
                for i in range(13)]
    btc_rows = [[end - STEP * (13 - i), 100, btc_closes[i], btc_volumes[i]]
                for i in range(13)]
    assets = [
        build_asset("xyz", "XYZ", 30, alt_closes, alt_volumes),
        build_asset("bitcoin", "BTC", 1, btc_closes, btc_volumes)
    ]
    report = {
        "observedAt": iso(observed), "publicationSlotMs": end,
        "coverage": {
            "duplicateIds": [], "duplicateRanks": [],
            "duplicateSymbols": {}, "staleAssets": []
        },
        "assets": assets
    }
    state = {
        "updatedAt": iso(observed), "publicationSlotMs": end,
        "observations": {
            "pilotAttemptId": "xyz", "pilotAttemptSlotMs": end,
            "series": {
                "xyz": {"exchange": "okx", "symbol": "XYZ-USDT",
                        "quote": "USDT", "bars": alt_rows},
                "bitcoin": {"exchange": "okx", "symbol": "BTC-USDT",
                            "quote": "USDT", "bars": btc_rows}
            }
        }
    }
    return (f"{index:040x}", published, report, state)


def add_rank_conflict_manifest(publication):
    report = publication[2]
    observed = report["observedAt"]
    report["assets"].append({
        "id": "unrelated-a", "symbol": "AAA", "rank": 50,
        "fresh": False, "observedAt": observed, "rankObservedAt": observed,
        "metrics": {}, "intervals": {"status": "unavailable"}
    })
    for rank in range(1, 1000):
        if rank not in (1, 30, 50):
            report["assets"].append({"id": f"filler-{rank}", "symbol": f"s{rank}",
                                     "rank": rank, "fresh": False, "intervals": {}})
    pages = [{
        "page": page, "expectedCount": 250, "count": 250, "received": 250,
        "accepted": 249 if page == 1 else 250, "error": None,
        "schemaDiagnostic": None, "status": "stale" if page == 1 else "ok"
    } for page in range(1, 5)]
    conflict_rows = [
        {"page": 1, "index": 50, "id": "unrelated-a", "rank": 50,
         "symbol": "AAA", "conflicts": ["rank"], "legacyDuplicate": False},
        {"page": 1, "index": 51, "id": "unrelated-b", "rank": 50,
         "symbol": "BBB", "conflicts": ["rank"], "legacyDuplicate": True}
    ]
    report["coverage"].update(
        pages=pages, uniqueAssets=999, duplicateIds=["unrelated-b"], duplicateRanks=[50])
    report["coverage"]["conflictManifest"] = {
        "format": "meridian-spot-rank-conflicts-v1",
        "schemaVersion": 1, "complete": True,
        "source": "coingecko-markets-pages", "pageCount": 4,
        "rawRowCount": 1000, "maxRows": 1000, "rows": conflict_rows, "outOfScope": [],
        "duplicateIds": [], "duplicateRanks": [50], "duplicateSymbols": {},
        "legacyDuplicateIds": ["unrelated-b"]
    }
    return publication


class SustainedMomentumTest(unittest.TestCase):
    def test_fixed_rule_accepts_inclusive_return_and_volume_boundaries(self):
        alt, btc = qualifying_bars()
        self.assertTrue(module.challenger(alt, btc))
        max_boundary = copy.deepcopy(alt)
        max_boundary[-1] = frozen.Bar(
            max_boundary[-1].end, 100, 106, 30, max_boundary[-1].market)
        self.assertTrue(module.challenger(max_boundary, btc))

    def test_fixed_rule_rejects_negative_or_underperforming_cases(self):
        alt, btc = qualifying_bars()
        changed = copy.deepcopy(alt)
        changed[-1] = frozen.Bar(changed[-1].end, 100, 106.01, 30, changed[-1].market)
        self.assertFalse(module.challenger(changed, btc))

        weaker = copy.deepcopy(alt)
        for index in (-3, -2, -1):
            weaker[index] = frozen.Bar(
                weaker[index].end, weaker[index].open, weaker[index].close,
                12, weaker[index].market)
        self.assertFalse(module.challenger(weaker, btc))

        too_few_positive = copy.deepcopy(alt)
        closes = [100, 99, 98, 99.96, 101.9592, 100.939608, 102]
        for index, close in zip(range(6, 13), closes):
            bar = too_few_positive[index]
            too_few_positive[index] = frozen.Bar(
                bar.end, bar.open, close, bar.volume, bar.market)
        self.assertFalse(module.challenger(too_few_positive, btc))

        strong_btc = copy.deepcopy(btc)
        strong_btc[-1] = frozen.Bar(
            strong_btc[-1].end, 100, 102, 100, strong_btc[-1].market)
        self.assertFalse(module.challenger(alt, strong_btc))

    def test_missing_or_unsynchronized_btc_is_unknown(self):
        alt, btc = qualifying_bars()
        self.assertIsNone(module.challenger(alt, btc[:-1]))
        unsynchronized = copy.deepcopy(btc)
        unsynchronized[-1] = frozen.Bar(
            unsynchronized[-1].end + STEP, 100, 101, 100,
            unsynchronized[-1].market)
        self.assertIsNone(module.challenger(alt, unsynchronized))
        other_venue = [
            frozen.Bar(bar.end, bar.open, bar.close, bar.volume,
                       ("binance", "BTCUSDT", "BTC", "USDT"))
            for bar in btc
        ]
        self.assertIsNone(module.challenger(alt, other_venue))

    def test_only_exact_btc_endpoints_are_required(self):
        alt, btc = qualifying_bars()
        self.assertTrue(module.challenger(alt, [btc[-7], btc[-1]]))
        self.assertIsNone(module.challenger(alt[:-1] + [None], btc))
        self.assertIsNone(module.challenger(alt, [btc[-7], btc[-1], btc[-1]]))
        rec = make_publication()
        series = rec[3]["observations"]["series"]["bitcoin"]
        series["bars"] = [series["bars"][-7], series["bars"][-1]]
        result = module.study([rec], iso(rec[1]))
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 1)
        self.assertEqual(result["prospectiveValidation"]["publicationCount"], 0)
        after = module.study([rec], iso(rec[1]-1))["prospectiveValidation"]
        self.assertEqual(after["status"], "awaiting_mature_outcomes")
        self.assertEqual(after["arms"]["sustainedMomentum"]["eligibleDenominator"], 1)
        self.assertEqual(after["arms"]["sustainedMomentum"]["warningsWithUnknownOutcome"], 1)

    def test_exact_decimal_one_percentage_point(self):
        alt, btc = qualifying_bars()
        alt[-1] = frozen.Bar(alt[-1].end, 100, 102.11, 30, alt[-1].market)
        btc[-1] = frozen.Bar(btc[-1].end, 100, 101.11, 30, btc[-1].market)
        self.assertTrue(module.challenger(alt, btc))
        btc[-1] = frozen.Bar(btc[-1].end, 100, 101.110001, 30, btc[-1].market)
        self.assertFalse(module.challenger(alt, btc))

    def test_ambiguous_btc_route_is_not_synchronized_evidence(self):
        publication = make_publication()
        duplicate = copy.deepcopy(publication[2]["assets"][1])
        duplicate["id"] = "btc-copy"
        duplicate["rank"] = 2
        publication[2]["assets"].append(duplicate)
        row = next(item for item in module.study([publication])["rows"]
                   if item["id"] == "xyz")
        self.assertEqual(row["reason"], "synchronized_verified_btc_history_unavailable")

    def test_paired_arms_share_rows_and_earliest_alert_is_publication(self):
        publication = make_publication()
        rule_time = iso(publication[1] - 1)
        result = module.study([publication], rule_time)
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 1)
        self.assertEqual(result["prospectiveValidation"]["publicationCount"], 1)
        self.assertEqual(result["arms"]["frozenBreakout"]["metrics"]["eligibleDenominator"], 1)
        self.assertEqual(result["arms"]["sustainedMomentum"]["metrics"]["eligibleDenominator"], 1)
        warning = result["arms"]["sustainedMomentum"]["warnings"][0]
        self.assertEqual(warning["publishedMs"], publication[1])
        self.assertEqual(warning["decision"], "warning")

    def test_per_id_cooldown_and_overlapping_positive_windows(self):
        cooldown = {}
        self.assertTrue(module.warning_for("xyz", True, 0, cooldown))
        self.assertFalse(module.warning_for("xyz", True, 5 * 60_000, cooldown))
        self.assertTrue(module.warning_for("xyz", True, 60 * 60_000, cooldown))
        self.assertFalse(module.warning_for("xyz", False, 120 * 60_000, cooldown))
        rows = [
            {"id": "xyz", "route": ["okx", "XYZ-USDT"],
             "publishedMs": 0, "hitAtMs": 50 * 60_000,
             "decision": "warning", "outcomeStatus": "hit", "commit": "a"},
            {"id": "xyz", "route": ["okx", "XYZ-USDT"],
             "publishedMs": 30 * 60_000, "hitAtMs": 70 * 60_000,
             "decision": "cooldown", "outcomeStatus": "hit", "commit": "b"},
            {"id": "xyz", "route": ["okx", "XYZ-USDT"],
             "publishedMs": 120 * 60_000, "hitAtMs": 180 * 60_000,
             "decision": "no_match", "outcomeStatus": "hit", "commit": "c"}
        ]
        episodes = module._episodes(rows)
        self.assertEqual(len(episodes), 2)
        self.assertFalse(episodes[0]["missed"])
        self.assertTrue(episodes[1]["missed"])
        self.assertEqual(episodes[0]["leadTimeMs"], 50 * 60_000)

    def test_missing_btc_and_algo_are_not_scored(self):
        no_btc = make_publication()
        no_btc[2]["assets"] = [asset for asset in no_btc[2]["assets"]
                               if asset["id"] != "bitcoin"]
        no_btc[3]["observations"]["series"].pop("bitcoin")
        no_btc[3]["observations"]["pilotAttemptId"] = "xyz"

        algo = make_publication(1)
        algo[2]["assets"][0]["id"] = "algorand"
        algo[3]["observations"]["series"]["algorand"] = (
            algo[3]["observations"]["series"].pop("xyz"))
        algo[3]["observations"]["pilotAttemptId"] = "algorand"
        result = module.study([no_btc, algo])
        rows = [row for row in result["rows"] if row["rank"] == 30]
        self.assertEqual(rows[0]["reason"], "synchronized_verified_btc_history_unavailable")
        self.assertEqual(rows[1]["status"], "excluded")
        self.assertEqual(rows[1]["reason"], "known_development_example")
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 0)
        self.assertEqual(result["unpairedFrozenDiagnostic"]["eligibleDenominator"], 1)
        self.assertTrue(all(row["id"] != "algorand"
                            for row in result["unpairedFrozenDiagnostic"]["rows"]))
        self.assertTrue(result["noQualifyingRows"])
        self.assertEqual(result["arms"]["sustainedMomentum"]["metrics"]["eligibleDenominator"], 0)

    def test_complete_rank_proof_recovers_only_unaffected_rows_in_the_paired_scorer(self):
        publication = add_rank_conflict_manifest(make_publication())
        before = copy.deepcopy(publication)
        before[2]["coverage"].pop("conflictManifest")

        conservative = module.study([before], iso(publication[1] - 1))
        recovered = module.study([publication], iso(publication[1] - 1))

        self.assertEqual(conservative["coverage"]["pairedEligibleRows"], 0)
        self.assertEqual(conservative["coverage"]["publicationCoverage"][0]
                         ["conflictManifestStatus"], "absent")
        self.assertEqual(recovered["coverage"]["pairedEligibleRows"], 1)
        self.assertEqual(recovered["coverage"]["publicationCoverage"][0]
                         ["conflictManifestStatus"], "complete")
        self.assertEqual(recovered["coverage"]["publicationCoverage"][0]
                         ["affectedConflictRows"], 2)
        xyz = next(row for row in recovered["rows"] if row["id"] == "xyz")
        self.assertEqual(xyz["status"], "eligible")
        conflict = next(row for row in recovered["rows"] if row["id"] == "unrelated-a")
        self.assertEqual(conflict["reason"], "rank_unverified_or_ambiguous")
        self.assertEqual(recovered["arms"]["frozenBreakout"]["metrics"]["eligibleDenominator"], 1)
        self.assertEqual(recovered["arms"]["sustainedMomentum"]["metrics"]["eligibleDenominator"], 1)
        self.assertEqual(recovered["unpairedFrozenDiagnostic"]["eligibleDenominator"], 0)

    def test_truncated_or_retained_data_inconsistent_manifests_fail_closed(self):
        publication = add_rank_conflict_manifest(make_publication())
        publication[2]["coverage"]["conflictManifest"]["rows"].pop()
        truncated = module.study([publication])
        self.assertEqual(truncated["coverage"]["pairedEligibleRows"], 0)
        self.assertEqual(truncated["coverage"]["publicationCoverage"][0]
                         ["conflictManifestStatus"], "untrusted")

        inconsistent = add_rank_conflict_manifest(make_publication(1))
        next(asset for asset in inconsistent[2]["assets"]
             if asset["id"] == "unrelated-a")["rank"] = 51
        result = module.study([inconsistent])
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 0)
        self.assertEqual(result["coverage"]["publicationCoverage"][0]
                         ["conflictManifestStatus"], "untrusted")

    def test_conflict_proof_does_not_bypass_btc_identity_or_freshness_checks(self):
        wrong_btc = add_rank_conflict_manifest(make_publication())
        next(asset for asset in wrong_btc[2]["assets"]
             if asset["id"] == "bitcoin")["symbol"] = "NOTBTC"
        identity_result = module.study([wrong_btc])
        self.assertEqual(identity_result["coverage"]["pairedEligibleRows"], 0)
        self.assertFalse(identity_result["coverage"]["publicationCoverage"][0]
                         ["synchronizedBtcHistory"])

        stale_btc = add_rank_conflict_manifest(make_publication(1))
        stale_btc[2]["coverage"]["staleAssets"] = ["bitcoin"]
        freshness_result = module.study([stale_btc])
        self.assertEqual(freshness_result["coverage"]["pairedEligibleRows"], 0)
        self.assertFalse(freshness_result["coverage"]["publicationCoverage"][0]
                         ["synchronizedBtcHistory"])

    def test_contradictory_rank_coverage_keeps_global_gate(self):
        pub = add_rank_conflict_manifest(make_publication())
        pub[2]["coverage"]["rankCoverage"] = {"status": "complete", "observedAssets": 1000}
        self.assertEqual(module.study([pub])["coverage"]["pairedEligibleRows"], 0)

    def test_scoped_replay_preserves_all_route_claimants(self):
        pub = add_rank_conflict_manifest(make_publication())
        assets = {asset["id"]: asset for asset in pub[2]["assets"]}
        assets["unrelated-a"]["intervals"] = copy.deepcopy(assets["xyz"]["intervals"])
        result = module.study([pub])
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 0)

    def test_missing_attested_owner_is_not_a_complete_manifest(self):
        pub = add_rank_conflict_manifest(make_publication())
        owner = next(a for a in pub[2]["assets"] if a["id"] == "unrelated-a")
        owner.update(id="substitute", symbol="SUB", rank=1000)
        result = module.study([pub])
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 0)
        self.assertEqual(result["coverage"]["publicationCoverage"][0]["conflictManifestStatus"], "untrusted")

    def test_conflict_proof_checks_btc_at_its_reported_rank(self):
        publication = add_rank_conflict_manifest(make_publication())
        btc = next(asset for asset in publication[2]["assets"]
                   if asset["id"] == "bitcoin")
        publication[2]["assets"] = [asset for asset in publication[2]["assets"]
                                      if asset["rank"] != 40]
        publication[2]["coverage"]["uniqueAssets"] = 998
        btc["rank"] = 40
        manifest = publication[2]["coverage"]["conflictManifest"]
        manifest["rows"] = [
            {"page": 1, "index": 40, "id": "bitcoin", "rank": 40,
             "symbol": "btc", "conflicts": ["rank"], "legacyDuplicate": False},
            {"page": 1, "index": 41, "id": "btc-copy", "rank": 40,
             "symbol": "BTX", "conflicts": ["rank"], "legacyDuplicate": True},
            {"page": 1, "index": 50, "id": "unrelated-a", "rank": 50,
             "symbol": "AAA", "conflicts": ["rank"], "legacyDuplicate": False},
            {"page": 1, "index": 51, "id": "unrelated-b", "rank": 50,
             "symbol": "BBB", "conflicts": ["rank"], "legacyDuplicate": True}
        ]
        manifest["duplicateRanks"] = [40, 50]
        manifest["legacyDuplicateIds"] = ["btc-copy", "unrelated-b"]
        publication[2]["coverage"].update(
            duplicateIds=["btc-copy", "unrelated-b"], duplicateRanks=[40, 50])
        publication[2]["coverage"]["pages"][0]["accepted"] = 248

        result = module.study([publication])

        self.assertEqual(result["coverage"]["publicationCoverage"][0]
                         ["conflictManifestStatus"], "complete")
        self.assertFalse(result["coverage"]["publicationCoverage"][0]
                         ["synchronizedBtcHistory"])
        self.assertEqual(result["coverage"]["pairedEligibleRows"], 0)


if __name__ == "__main__":
    unittest.main()

import copy
import gzip
import json
import sys
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
from spot_discovery import build, candles, collect, intervals, iso, Client, RateLimited, CG
from publish_spot_discovery import MAX_REPORT_BYTES, encoded
from publish_spot_discovery import snapshot
from publish_spot_discovery import run

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def row(rank, now=NOW):
    return {"id": f"coin-{rank}", "symbol": f"s{rank}", "name": f"Coin {rank}",
            "market_cap_rank": rank, "last_updated": iso(now), "current_price": 10,
            "total_volume": 1000, "market_cap": 10000, "price_change_percentage_24h": 1}


class Pages:
    def __init__(self, pages):
        self.pages = pages

    def get(self, root, path, params=None):
        result = self.pages[params["page"] - 1]
        if isinstance(result, Exception):
            raise result
        return copy.deepcopy(result)


def pages(now=NOW):
    return [[row(i, now) for i in range(start, start + 250)] for start in (1, 251, 501, 751)]


def bar(start, opening=10, close=11, volume=50):
    ms = int(start.timestamp() * 1000)
    return [ms, str(opening), "12", "9", str(close), "0", ms + 299999, str(volume)]


def observation(now=NOW):
    rows = [bar(now - timedelta(minutes=m)) for m in (15, 10, 5)]
    five, fifteen = candles(rows, now)
    return {"market": {"exchange": "binance", "symbol": "S1USDT", "base": "S1", "quote": "USDT",
                       "identitySource": "coingecko-binance-ticker", "observedAt": iso(now)},
            "fiveMinute": five, "fifteenMinute": fifteen, "observedAt": iso(now), "status": "available"}


class DiscoveryTests(unittest.TestCase):
    def test_pagination_failures_duplicates_and_wrappers(self):
        data = pages()
        data[1][0] = copy.deepcopy(data[0][0])
        data[2][0]["symbol"] = data[0][0]["symbol"]
        rows, cov = collect(Pages(data), NOW)
        self.assertEqual(cov["status"], "partial")
        self.assertEqual(cov["duplicateIds"], ["coin-1"])
        self.assertEqual(cov["rankCoverage"]["status"], "partial")
        self.assertEqual(cov["duplicateSymbols"]["s1"], ["coin-1", "coin-501"])
        self.assertEqual(len(rows), 999)
        data[1] = OSError("down")
        rows, cov = collect(Pages(data), NOW)
        self.assertEqual(cov["pages"][1]["status"], "failed")
        self.assertEqual(cov["status"], "partial")
        self.assertEqual(len(rows), 750)

    def test_three_partial_days_build_history_without_granting_membership(self):
        state = None
        for day in range(3):
            now = NOW + timedelta(days=day)
            data = pages(now)
            data[0][0]["id"] = "bitcoin"
            data[0][1]["last_updated"] = iso(now - timedelta(hours=2))
            data[3] = data[3][:248]
            candidate = data[3][150 - day]
            candidate.update(id="candidate", current_price=10 + day, total_volume=100 + day,
                             price_change_percentage_24h=4)
            rows, cov = collect(Pages(data), now)
            report, state = build(rows, cov, {}, state, now)
            asset = next(a for a in report["assets"] if a["id"] == "candidate")
            self.assertEqual((cov["status"], asset["entry"], state["baselineAt"]),
                             ("partial", "unknown", None))
            self.assertEqual(asset["persistenceDays"], 1 + day)
            self.assertEqual(asset["metrics"]["relativeStrengthPct"], 3)
            self.assertNotIn("coin-2", state["assets"])
            self.assertEqual([x["type"] for x in report["signals"]], ["breakout"] if day == 2 else [])
        self.assertEqual(report["signals"][0]["detectedAt"], iso(now))
        data = pages(now)
        data[0][0]["id"] = "bitcoin"
        data[3][148]["id"] = "candidate"
        rows, cov = collect(Pages(data), now)
        report, state = build(rows, cov, {}, state, now)
        self.assertEqual(state["baselineAt"], iso(now))
        self.assertEqual([x["type"] for x in report["signals"]], ["breakout"])
        self.assertNotIn("membershipConfirmed", state["assets"]["candidate"])

    def test_conflicting_rank_and_id_reject_all_affected_retained_observations(self):
        data = pages()
        data[0][1]["id"] = "bitcoin"
        data[3][0].update(id="bitcoin", market_cap_rank=3)
        rows, cov = collect(Pages(data), NOW)
        report, state = build(rows, cov, {}, None, NOW)
        self.assertNotIn("bitcoin", state["assets"])
        self.assertNotIn("coin-3", state["assets"])
        self.assertTrue(all(a["metrics"]["relativeStrengthPct"] is None for a in report["assets"]))
        self.assertEqual(state["assets"]["coin-4"]["history"][0]["rank"], 4)
        self.assertIsNone(state["baselineAt"])

    def test_conflict_manifest_covers_retained_and_discarded_rows(self):
        data = pages()
        data[0][1].update(id="shared-id", symbol="Mixed")
        data[0][2].update(market_cap_rank=2, symbol="mixed")
        data[3][0].update(id="shared-id", symbol="other")

        rows, coverage = collect(Pages(data), NOW)
        manifest = coverage["conflictManifest"]

        self.assertTrue(manifest["complete"])
        self.assertEqual(manifest["rawRowCount"], 1000)
        self.assertEqual(manifest["duplicateIds"], ["shared-id"])
        self.assertEqual(manifest["duplicateRanks"], [2])
        self.assertEqual(manifest["duplicateSymbols"], {"mixed": ["shared-id", "coin-3"]})
        self.assertEqual(manifest["legacyDuplicateIds"], ["coin-3", "shared-id"])
        self.assertEqual(coverage["duplicateRanks"], [2])
        self.assertEqual(coverage["duplicateSymbols"], {})
        self.assertEqual(
            [(item["page"], item["index"], item["id"], item["rank"], item["symbol"],
              item["conflicts"]) for item in manifest["rows"]],
            [(1, 1, "shared-id", 2, "Mixed", ["id", "rank", "symbol"]),
             (1, 2, "coin-3", 2, "mixed", ["rank", "symbol"]),
             (4, 0, "shared-id", 751, "other", ["id"])]
        )
        self.assertEqual(len(rows), 998)

    def test_conflict_manifest_is_incomplete_for_truncated_or_malformed_pages(self):
        truncated = pages()
        truncated[3] = truncated[3][:-1]
        _, coverage = collect(Pages(truncated), NOW)
        self.assertFalse(coverage["conflictManifest"]["complete"])

        malformed = pages()
        malformed[0][0]["symbol"] = None
        _, coverage = collect(Pages(malformed), NOW)
        self.assertFalse(coverage["conflictManifest"]["complete"])

    def test_out_of_domain_rank_keeps_id_and_symbol_as_exclusions(self):
        for other_rank in (1001, None):
            data = pages()
            data[1][10].update(id="coin-1", symbol="s2", market_cap_rank=other_rank)
            _, coverage = collect(Pages(data), NOW)
            proof = coverage["conflictManifest"]
            self.assertTrue(proof["complete"])
            self.assertEqual(proof["outOfScope"], [
                {"page": 2, "index": 10, "id": "coin-1", "rank": other_rank, "symbol": "s2"}
            ])

    def test_oversized_manifest_obeys_publisher_byte_budget(self):
        data = pages()
        for index, asset in enumerate(data[3]):
            asset["market_cap_rank"] = index + 1
        _, coverage = collect(Pages(data), NOW)
        self.assertEqual(coverage["conflictManifest"]["reason"], "byte_limit")
        self.assertFalse(coverage["conflictManifest"]["complete"])
        self.assertEqual(len(coverage["duplicateIds"]), 250)

    def test_midnight_and_regressing_source_do_not_fabricate_observation_days(self):
        source = NOW.replace(hour=23, minute=58)
        rows, cov = collect(Pages(pages(source)), source)
        _, state = build(rows, cov, {}, None, source)
        now = source + timedelta(minutes=5)
        rows, cov = collect(Pages(pages(source)), now)
        report, state = build(rows, cov, {}, state, now)
        self.assertEqual(report["assets"][0]["persistenceDays"], 1)
        rows, cov = collect(Pages(pages(now)), now)
        _, state = build(rows, cov, {}, state, now)
        current_history = copy.deepcopy(state["assets"]["coin-1"]["history"])
        rows, cov = collect(Pages(pages(source)), now + timedelta(minutes=1))
        _, state = build(rows, cov, {}, state, now + timedelta(minutes=1))
        self.assertEqual(state["assets"]["coin-1"]["history"], current_history)
        self.assertEqual(len(current_history), 2)

    def test_short_page_retains_rows_without_changing_absence_or_evidence(self):
        baseline_rows, baseline_coverage = collect(Pages(pages()), NOW)
        _, state = build(baseline_rows, baseline_coverage, {}, None, NOW)
        baseline_at = state["baselineAt"]
        missing_record_history = copy.deepcopy(state["assets"]["coin-999"]["history"])
        original_signals = copy.deepcopy(state["signals"])

        data = pages()
        data[3] = data[3][:248]
        rows, coverage = collect(Pages(data), NOW)
        page = coverage["pages"][3]
        self.assertEqual((page["status"], page["expectedCount"], page["received"], page["accepted"]),
                         ("partial", 250, 248, 248))
        self.assertEqual(page["count"], 248)
        self.assertEqual(len(rows), 998)
        self.assertEqual(coverage["status"], "partial")

        report, state = build(rows, coverage, {}, state, NOW)
        self.assertEqual(report["signals"], original_signals)
        self.assertEqual(state["baselineAt"], baseline_at)
        self.assertFalse(state["assets"]["coin-999"]["absent"])
        self.assertFalse(state["assets"]["coin-1000"]["absent"])
        self.assertEqual(state["assets"]["coin-999"]["history"], missing_record_history)
        self.assertFalse(any(signal["type"] in ("new", "reentry") for signal in report["signals"]))

    def test_stale_prices_do_not_block_verified_rank_membership(self):
        data = pages()
        data[1][10]["last_updated"] = iso(NOW - timedelta(hours=1))
        data[2][4]["last_updated"] = None
        del data[0][0]["current_price"]
        for index, price in enumerate((float("nan"), float("inf"), 0, -1), start=1):
            data[0][index]["current_price"] = price
        rows, coverage = collect(Pages(data), NOW)
        self.assertEqual(coverage["status"], "partial")
        self.assertEqual(coverage["rankCoverage"]["status"], "complete")
        report, state = build(rows, coverage, {}, None, NOW)
        self.assertEqual(state["baselineAt"], iso(NOW))
        self.assertEqual(report["assets"][0]["entry"], "baseline")
        self.assertEqual(report["coverage"]["priceFreshness"],
                         {"current": 993, "stale": 1, "unknown": 6})

        incomplete = pages()
        incomplete[3] = incomplete[3][:-1]
        rows, coverage = collect(Pages(incomplete), NOW)
        report, state = build(rows, coverage, {}, state, NOW)
        self.assertEqual(coverage["rankCoverage"]["status"], "partial")
        self.assertFalse(state["assets"]["coin-1000"]["absent"])
        self.assertEqual(report["signals"], [])

        old_page = pages()
        old_page[3][-1]["id"] = "coin-1001"
        rows, coverage = collect(Pages(old_page), NOW)
        report, state = build(rows, coverage, {}, state, NOW + timedelta(minutes=31))
        self.assertEqual(report["coverage"]["rankCoverage"]["status"], "partial")
        self.assertFalse(state["assets"]["coin-1000"]["absent"])
        self.assertEqual(report["signals"], [])

        later = NOW + timedelta(minutes=32)
        complete = pages(later)
        complete[3][-1]["id"] = "coin-1001"
        complete[0][0]["last_updated"] = iso(later - timedelta(hours=1))
        rows, coverage = collect(Pages(complete), later)
        report, state = build(rows, coverage, {}, state, later)
        self.assertEqual(coverage["status"], "partial")
        self.assertEqual(coverage["rankCoverage"]["status"], "complete")
        self.assertTrue(state["assets"]["coin-1000"]["absent"])
        self.assertEqual(next(a for a in report["assets"] if a["id"] == "coin-1001")["entry"], "new")
        self.assertEqual([(signal["id"], signal["type"]) for signal in report["signals"]],
                         [("coin-1001", "new")])

    def test_malformed_page_shapes_are_explicit_and_bounded(self):
        data = pages()
        data[3] = {"unexpected": "sentinel-payload-value"}
        rows, coverage = collect(Pages(data), NOW)
        page = coverage["pages"][3]
        self.assertEqual(page["status"], "failed")
        self.assertEqual((page["received"], page["accepted"]), (0, 0))
        self.assertEqual(page["error"], "unexpected_payload_shape")
        self.assertEqual(page["schemaDiagnostic"], {"expected": "array", "received": "dict"})
        self.assertNotIn("sentinel-payload-value", json.dumps(page))
        self.assertEqual(len(rows), 750)
        self.assertEqual(coverage["status"], "partial")

        data = pages()
        data[0][0] = "not an asset"
        rows, coverage = collect(Pages(data), NOW)
        page = coverage["pages"][0]
        self.assertEqual(page["status"], "failed")
        self.assertEqual((page["received"], page["accepted"]), (250, 249))
        self.assertEqual(page["error"], "unexpected_row_shape")
        self.assertEqual(page["schemaDiagnostic"],
                         {"expected": "object", "received": "str", "index": 0})
        self.assertEqual(len(rows), 999)

    def test_candles_missing_malformed_and_no_rolling_volume(self):
        bars = [bar(NOW - timedelta(minutes=m)) for m in (15, 10, 5)]
        five, fifteen = candles(bars, NOW)
        self.assertEqual(five["volumeQuote"], 50)
        self.assertEqual(fifteen["volumeQuote"], 150)
        self.assertEqual(len(fifteen["bars"]), 3)
        self.assertEqual(fifteen["openQuote"], 10)
        self.assertIsNone(candles([bars[0], bars[2]], NOW)[1])
        self.assertEqual(candles([bars[0], bars[0], bars[2]], NOW), (None, None))
        invalid = copy.deepcopy(bars)
        invalid[0][6] += 1
        self.assertEqual(candles(invalid, NOW), (None, None))
        self.assertEqual(candles(bars, NOW + timedelta(minutes=11)), (None, None))

    def test_baseline_partial_absence_new_reentry_and_signal(self):
        data = pages()
        rows, cov = collect(Pages(data), NOW)
        report, state = build(rows, cov, {}, None, NOW)
        self.assertEqual(report["assets"][0]["entry"], "baseline")
        data[0][0] = row(1001)
        data[0][0]["market_cap_rank"] = 1
        partial = copy.deepcopy(data)
        partial[1] = OSError("offline")
        rows, cov = collect(Pages(partial), NOW)
        report, state = build(rows, cov, {}, state, NOW)
        self.assertEqual(report["assets"][0]["entry"], "unknown")
        self.assertFalse(state["assets"]["coin-1"]["absent"])
        rows, cov = collect(Pages(data), NOW)
        report, state = build(rows, cov, {}, state, NOW)
        self.assertEqual(report["assets"][0]["entry"], "new")
        self.assertTrue(state["assets"]["coin-1"]["absent"])
        self.assertEqual(len(report["signals"]), 1)
        new_signal = copy.deepcopy(report["signals"][0])
        self.assertEqual((new_signal["id"], new_signal["type"], new_signal["rank"]), ("coin-1001", "new", 1))
        self.assertIsNone(new_signal["market"])
        self.assertEqual((new_signal["marketStatus"], new_signal["marketReason"]),
                         ("unknown", "no_verified_market"))
        self.assertIsNone(new_signal["quote"])
        self.assertEqual(new_signal["quoteStatus"], "unknown")
        rows, cov = collect(Pages(pages()), NOW)
        report, state = build(rows, cov, {"coin-1": observation()}, state, NOW)
        self.assertEqual(report["assets"][0]["entry"], "reentry")
        self.assertEqual(len(report["signals"]), 2)
        self.assertEqual(report["signals"][0], new_signal)
        reentry = report["signals"][1]
        self.assertEqual((reentry["id"], reentry["type"], reentry["rank"]), ("coin-1", "reentry", 1))
        self.assertNotEqual(reentry["eventId"], new_signal["eventId"])
        self.assertEqual(reentry["market"]["symbol"], "S1USDT")
        original_signals = copy.deepcopy(report["signals"])
        state = json.loads(encoded(state))
        rows, cov = collect(Pages(pages()), NOW)
        report, state = build(rows, cov, {"coin-1": observation()}, state, NOW)
        self.assertEqual(report["signals"], original_signals)

    def test_stale_after_collection_and_missing_intervals(self):
        rows, cov = collect(Pages(pages()), NOW)
        report, state = build(rows, cov, {"coin-1": observation()}, None, NOW + timedelta(minutes=11))
        self.assertEqual(report["assets"][0]["intervals"]["status"], "unavailable")
        self.assertEqual(report["assets"][0]["intervals"]["reason"], "stale_candles")
        self.assertEqual(report["assets"][1]["candidateStatus"], "paper_unavailable")
        rows, cov = collect(Pages(pages()), NOW)
        report, state = build(rows, cov, {}, state, NOW + timedelta(minutes=31))
        self.assertEqual(report["coverage"]["status"], "partial")
        self.assertEqual(report["coverage"]["rankCoverage"]["status"], "partial")
        self.assertEqual(report["coverage"]["pages"][0]["status"], "stale")

    def test_multiday_movement_and_bounded_public_payload(self):
        state = None
        for day in range(3):
            current = NOW + timedelta(days=day)
            data = pages(current)
            if day == 2:
                data[0][0]["total_volume"] = 2000
                data[0][0]["price_change_percentage_24h"] = 5
                data[0][1]["id"] = "bitcoin"
                data[0][1]["price_change_percentage_24h"] = 0
            rows, cov = collect(Pages(data), current)
            report, state = build(rows, cov, {}, state, current)
        asset = report["assets"][0]
        self.assertEqual(asset["persistenceDays"], 3)
        self.assertEqual(asset["rankMovement"], 0)
        self.assertIsNone(asset["metrics"]["liquidityUsd"])
        self.assertNotIn("history", asset)
        self.assertLess(len(encoded(report)), MAX_REPORT_BYTES)
        json.loads(encoded(state))

    def test_multiday_renewal_is_neutral_without_liquidity(self):
        state = None
        for day in range(3):
            current = NOW + timedelta(days=day)
            data = pages(current)
            data[0][2]["id"] = "bitcoin"
            data[0][2]["price_change_percentage_24h"] = 0
            if day == 2:
                data[0][0], data[0][1] = data[0][1], data[0][0]
                data[0][0]["market_cap_rank"] = 1
                data[0][1]["market_cap_rank"] = 2
                data[0][0]["total_volume"] = 2000
                data[0][0]["current_price"] = 12
                data[0][0]["price_change_percentage_24h"] = 5
            rows, cov = collect(Pages(data), current)
            report, state = build(rows, cov, {}, state, current)
        asset = report["assets"][0]
        self.assertEqual(asset["id"], "coin-2")
        self.assertEqual(asset["rankMovement"], 1)
        self.assertEqual(asset["rankMovementReferenceAt"], iso(NOW + timedelta(days=1)))
        self.assertEqual(asset["renewedStrength"], "renewed_strength")
        self.assertEqual(asset["emerging"], "watchlist_liquidity_unknown")
        self.assertIsNone(asset["metrics"]["liquidityUsd"])
        self.assertEqual((asset["classification"], asset["classificationReason"]),
                         ("neutral", "liquidity_unavailable"))
        event = next(signal for signal in report["signals"] if signal["id"] == "coin-2")
        self.assertEqual(event["type"], "breakout")
        self.assertIsNone(event["market"])
        self.assertEqual(event["marketStatus"], "unknown")

    def test_corrupt_or_missing_prior_state_fails_closed(self):
        def fake_api(path):
            if "/git/ref/" in path:
                return {"object": {"sha": "head"}}
            if "/git/commits/" in path:
                return {"tree": {"sha": "tree"}}
            if "/git/trees/" in path:
                return {"truncated": False, "tree": [{"path": "spot-discovery.json",
                                                       "type": "blob", "mode": "100644", "sha": "s"}]}
            raise AssertionError(path)
        with patch("publish_spot_discovery.api", side_effect=fake_api):
            with self.assertRaisesRegex(ValueError, "mismatch"):
                snapshot("owner/repo")

    def test_publisher_commits_state_and_report_atomically(self):
        data = pages()
        rows, cov = collect(Pages(data), NOW)
        with patch("publish_spot_discovery.snapshot", return_value=("head", None, None)), \
                patch("publish_spot_discovery.Client.get", side_effect=TimeoutError), \
                patch("publish_spot_discovery.collect", return_value=(rows, cov)), \
                patch("publish_spot_discovery.intervals", return_value={}), \
                patch("publish_spot_discovery.tree_entries", return_value={}), \
                patch("publish_spot_discovery.commit_files", return_value="commit") as commit:
            self.assertEqual(run("owner/repo"), "commit")
            args = commit.call_args.args
            self.assertEqual(args[1], "head")
            self.assertEqual(set(args[2]), {"spot-discovery.json", "spot-discovery-state.json.gz",
                                            "spot-discovery-early-warning.json", "spot-discovery-first-sample.json"})
            sidecar = json.loads(args[2]["spot-discovery-early-warning.json"])
            self.assertEqual(sidecar["mode"], "observe_only")
            self.assertEqual(len(sidecar["coins"]), 6)
            sampled = json.loads(args[2]["spot-discovery-first-sample.json"])
            self.assertEqual(sampled["observedAt"], sidecar["observedAt"])
            self.assertEqual(sampled["assessment"]["status"], "no_sample")
            state = json.loads(gzip.decompress(args[2]["spot-discovery-state.json.gz"]))["state"]
            report = json.loads(args[2]["spot-discovery.json"])
            self.assertEqual(state["schemaVersion"], report["schemaVersion"])
            self.assertEqual(len(report["assets"]), 1000)

    def test_market_resolution_requires_coingecko_identity(self):
        class Fake:
            def get(self, root, path, params=None):
                if path == "/exchangeInfo":
                    return {"symbols": [{"symbol": "S1USDT", "baseAsset": "S1", "quoteAsset": "USDT",
                                         "status": "TRADING", "isSpotTradingAllowed": True}]}
                if path.endswith("/tickers"):
                    return {"tickers": [{"base": "S1", "target": "USDT", "market": {"identifier": "binance"},
                                         "is_stale": False, "is_anomaly": False}]}
                return [bar(NOW - timedelta(minutes=m)) for m in (15, 10, 5)]
        found = intervals(Fake(), [row(1)], NOW)
        self.assertEqual(found["coin-1"]["status"], "available")
        self.assertEqual(found["coin-1"]["market"]["quote"], "USDT")
        self.assertEqual(intervals(Fake(), [row(1), row(2)], NOW), {})

    def test_provider_underscore_and_displaced_boundary(self):
        data = pages()
        data[2][197]["id"] = "ubs_umint_eth"
        class Displaced(Pages):
            calls = 0

            def get(self, root, path, params=None):
                values = super().get(root, path, params)
                if params["page"] == 4:
                    self.calls += 1
                    if self.calls == 1:
                        values[-2]["market_cap_rank"] = 1001
                return values
        client = Displaced(data)
        rows, cov = collect(client, NOW)
        self.assertEqual(client.calls, 2)
        self.assertEqual(rows[697]["id"], "ubs_umint_eth")
        self.assertEqual(cov["rankCoverage"]["status"], "complete")
        self.assertTrue(cov["pages"][-1]["refetched"])
        data[2][197]["id"] = "../invalid"
        rows, cov = collect(Pages(data), NOW)
        self.assertEqual(cov["uniqueAssets"], 999)
        self.assertEqual(cov["rankCoverage"]["status"], "partial")

    def test_stale_batch_requires_unique_matching_fresh_quote(self):
        class Refresh(Pages):
            def get(self, root, path, params=None):
                if "ids" not in params:
                    return super().get(root, path, params)
                self.request = params["ids"]
                return [dict(row(1), current_price=11), dict(row(2), symbol="wrong"),
                        dict(row(3), market_cap_rank=4), row(4, NOW + timedelta(seconds=1)),
                        row(5), row(5), row(7, NOW - timedelta(hours=2))]

        data = pages()
        for item in data[0][:7]:
            item["last_updated"] = iso(NOW - timedelta(hours=1))
        client = Refresh(data)
        rows, cov = collect(client, NOW)
        self.assertEqual(client.request, ",".join("coin-" + str(i) for i in range(1, 8)))
        self.assertEqual(rows[0]["current_price"], 11)
        self.assertEqual(cov["staleAssets"], ["coin-" + str(i) for i in range(2, 8)])
        self.assertEqual(cov["status"], "partial")
        self.assertEqual(cov["rankCoverage"]["status"], "complete")

    def test_stale_refresh_preserves_rank_clock_and_fails_closed(self):
        data = pages()
        data[2][197]["last_updated"] = iso(NOW - timedelta(hours=2))
        for response, status in (([row(698)], "complete"), (None, "partial"),
                                 (RateLimited("blocked"), "partial")):
            class Refresh(Pages):
                def get(self, root, path, params=None):
                    if "ids" not in params:
                        return super().get(root, path, params)
                    if isinstance(response, Exception):
                        raise response
                    return response
            rows, cov = collect(Refresh(data), NOW)
            self.assertEqual(cov["status"], status)
            self.assertEqual(rows[697]["_pageObservedAt"], iso(NOW))
            report, _ = build(rows, cov, {}, None, NOW)
            self.assertEqual(report["coverage"]["priceFreshness"]["current"],
                             1000 if status == "complete" else 999)

    def test_rate_limit_stops_further_provider_requests(self):
        error = HTTPError(CG, 429, "rate limited", {}, None)
        with patch("spot_discovery.urlopen", side_effect=error) as request, patch("spot_discovery.time.sleep"):
            client = Client()
            with self.assertRaises(RateLimited) as initial:
                client.get(CG, "/coins/markets")
            with self.assertRaises(RateLimited) as blocked:
                client.get(CG, "/coins/markets")
            self.assertEqual(initial.exception.code, 429)
            self.assertIsNone(blocked.exception.code)
            self.assertEqual(request.call_count, 1)
        _, coverage = collect(Pages([HTTPError(CG, 403, "forbidden", {}, None)] * 4), NOW)
        self.assertEqual(coverage["pages"][0]["httpStatus"], 403)


if __name__ == "__main__":
    unittest.main()


class FinalBoundaryTests(unittest.TestCase):
    def test_overlap_on_earlier_page_or_repeated_id_and_rank(self):
        for page, prior, missing, same_id in ((3, 500, 673, False), (4, 748, 752, True),
                                              (2, 249, 251, True)):
            with self.subTest(page=page):
                data = pages()
                broken = copy.deepcopy(data[page-1])
                target = broken[(missing-1) % 250]
                target["market_cap_rank"] = prior
                if same_id:
                    target["id"] = f"coin-{prior}"
                calls = []

                def get(root, path, params):
                    current = params["page"]
                    calls.append(current)
                    return broken if current == page and calls.count(current) == 1 else data[current-1]

                client = Pages(data)
                client.get = get
                assets, coverage = collect(client, NOW)
                if page < 4:
                    self.assertEqual(calls, [1, 2, 3, 4])
                    self.assertEqual(len(assets), 999)
                    continue
                self.assertEqual(len(calls), 5)
                self.assertEqual(len(assets), 1000)
                self.assertTrue(coverage["pages"][page-1]["refetched"])
                self.assertEqual(coverage["duplicateIds"], [])


    def test_full_page_retry_only_when_complete_and_unique(self):
        for duplicate, missing in ((673, 752), (750, 903)):
            for mode in ("fixed", "duplicate_id", "still_missing", "limited"):
                with self.subTest(duplicate=duplicate, mode=mode):
                    data = pages()
                    broken = copy.deepcopy(data[3])
                    broken[missing-751]["market_cap_rank"] = duplicate
                    retry = copy.deepcopy(data[3])
                    if mode == "duplicate_id":
                        retry[0]["id"] = data[0][0]["id"]
                    if mode == "still_missing":
                        retry = broken
                    client = Pages(data)
                    calls = []

                    def get(root, path, params):
                        page = params["page"]
                        calls.append(page)
                        if page != 4:
                            return data[page-1]
                        if calls.count(4) == 1:
                            return broken
                        if mode == "limited":
                            raise RateLimited("429")
                        return retry

                    client.get = get
                    assets, coverage = collect(client, NOW)
                    self.assertEqual(calls, [1, 2, 3, 4, 4])
                    self.assertEqual(len(assets), 1000 if mode == "fixed" else 999)
                    self.assertEqual(missing in {a["market_cap_rank"] for a in assets}, mode == "fixed")
                    self.assertEqual(bool(coverage["pages"][-1].get("refetched")), mode == "fixed")

import copy
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spot_discovery import BINANCE, CG, RateLimited, iso
from spot_observations import HORIZON, STEP, _series, intervals
from publish_spot_discovery import MAX_REPORT_BYTES, SourceUnavailable, encoded, public_observations, run
from spot_discovery import build, collect
from test_spot_discovery import Pages, pages

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


def row(rank):
    return {"id": f"coin-{rank}", "market_cap_rank": rank}


def candle(start, price=10):
    return [start, str(price), "12", "9", "11", "0", start + STEP - 1, "50"]


class Provider:
    def __init__(self):
        self.calls = []
        self.limit = False
        self.klines = None

    def get(self, root, path, params=None):
        self.calls.append((root, path, params))
        if path == "/exchangeInfo":
            return {"symbols": [{"symbol": f"S{i}USDT", "baseAsset": f"S{i}",
                                 "quoteAsset": "USDT", "status": "TRADING",
                                 "isSpotTradingAllowed": True} for i in range(1, 1001)]}
        if path.endswith("/tickers"):
            if self.limit:
                raise RateLimited()
            number = path.split("/")[2].split("-")[1]
            return {"tickers": [{"base": f"S{number}", "target": "USDT",
                                 "market": {"identifier": "binance"},
                                 "is_stale": False, "is_anomaly": False}]}
        if path == "/ticker/price":
            return [{"symbol": f"S{i}USDT", "price": str(i)} for i in range(1, 1001)]
        if path == "/klines":
            if self.klines is not None:
                return copy.deepcopy(self.klines)
            return [candle(t) for t in range(params["startTime"], params["endTime"] + 1, STEP)]
        raise AssertionError(path)


class ObservationTests(unittest.TestCase):
    def test_rotation_covers_1000_with_bounded_budget_and_real_quote(self):
        state = {}
        rows = [row(i) for i in range(1, 1001)]
        provider = Provider()
        for i in range(250):
            provider.calls.clear()
            found = intervals(provider, rows, state, NOW + timedelta(minutes=5 * i))
            self.assertLessEqual(sum(path.endswith("/tickers") for _, path, _ in provider.calls), 4)
        self.assertEqual(len(state["observations"]["markets"]), 1000)
        self.assertEqual(found["coin-1000"]["market"]["symbol"], "S1000USDT")
        self.assertEqual(found["coin-1000"]["quote"]["price"], 1000)
        self.assertIsNone(found["coin-1000"]["fiveMinute"])
        self.assertLessEqual(len(state["observations"]["series"]), 100)

    def test_watermark_missing_backfill_and_duplicates(self):
        provider = Provider()
        end = int(NOW.timestamp() * 1000)
        start = end - HORIZON * STEP
        gap = start + 10 * STEP
        provider.klines = [candle(t) for t in range(start, end, STEP) if t != gap]
        provider.klines.append(copy.deepcopy(provider.klines[-1]))
        saved, five, fifteen, coverage = _series(provider, "S1USDT", {}, NOW)
        self.assertEqual(len(saved["bars"]), HORIZON - 1)
        self.assertEqual(coverage["contiguousThrough"], iso(datetime.fromtimestamp(gap / 1000, timezone.utc)))
        self.assertEqual(len(coverage["missing"]), 1)
        self.assertEqual(len(fifteen["bars"]), 3)
        self.assertEqual(five["volumeQuote"], 50)
        provider.klines = [candle(gap), candle(gap)]
        saved, _, _, coverage = _series(provider, "S1USDT", saved, NOW)
        self.assertEqual(provider.calls[-1][2]["startTime"], gap)
        self.assertEqual(len(saved["bars"]), HORIZON)
        self.assertEqual(coverage["missing"], [])
        self.assertEqual(coverage["contiguousThrough"], iso(NOW))

    def test_conflicting_duplicates_are_not_evidence(self):
        provider = Provider()
        end = int(NOW.timestamp() * 1000)
        provider.klines = [candle(end - STEP), candle(end - STEP, 20)]
        saved, five, _, coverage = _series(provider, "S1USDT", {}, NOW)
        self.assertEqual(saved["bars"], [])
        self.assertIsNone(five)
        self.assertEqual(coverage["storedBars"], 0)

    def test_conflicting_previously_saved_bar_rewinds_watermark(self):
        provider = Provider()
        end = int(NOW.timestamp() * 1000)
        start = end - HORIZON * STEP
        gap = end - STEP
        conflict = start + STEP
        provider.klines = [candle(t) for t in range(start, end, STEP) if t != gap]
        saved, _, _, coverage = _series(provider, "S1USDT", {}, NOW)
        self.assertEqual(coverage["contiguousThrough"], iso(NOW - timedelta(minutes=5)))
        provider.klines = [candle(conflict, 20), candle(gap)]
        saved, _, _, coverage = _series(provider, "S1USDT", saved, NOW)
        self.assertEqual(coverage["contiguousThrough"], iso(datetime.fromtimestamp(conflict / 1000, timezone.utc)))
        self.assertEqual(coverage["missing"], [{
            "startAt": iso(datetime.fromtimestamp(conflict / 1000, timezone.utc)),
            "endAt": iso(datetime.fromtimestamp((conflict + STEP) / 1000, timezone.utc))}])
        self.assertIsNone(coverage["historyTruncated"])

    def test_long_outage_and_rank_dropout_preserve_original_watermark(self):
        provider, state = Provider(), {}
        first = intervals(provider, [row(1)], state, NOW)
        self.assertEqual(first["coin-1"]["barCoverage"]["contiguousThrough"], iso(NOW))
        intervals(provider, [{"id": "coin-1", "market_cap_rank": 101}], state, NOW + timedelta(hours=25))
        self.assertNotIn("coin-1", state["observations"]["series"])
        self.assertIn("coin-1", state["observations"]["barHistory"])
        restored = intervals(provider, [row(1)], state, NOW + timedelta(hours=30))
        coverage = restored["coin-1"]["barCoverage"]
        self.assertEqual(coverage["contiguousThrough"], iso(NOW))
        self.assertEqual(coverage["historyTruncated"],
                         {"startAt": iso(NOW), "endAt": iso(NOW + timedelta(hours=6))})
        again = intervals(provider, [row(1)], state, NOW + timedelta(hours=31))
        self.assertEqual(again["coin-1"]["barCoverage"]["contiguousThrough"], iso(NOW))
        self.assertEqual(again["coin-1"]["barCoverage"]["historyTruncated"]["endAt"],
                         iso(NOW + timedelta(hours=6)))

    def test_aged_gap_does_not_expand_over_later_observed_bars(self):
        provider = Provider()
        end = int(NOW.timestamp() * 1000)
        start = end - HORIZON * STEP
        provider.klines = [candle(t) for t in range(start, end, STEP) if t != start]
        saved, _, _, _ = _series(provider, "S1USDT", {}, NOW)
        provider.klines = None
        saved, _, _, coverage = _series(provider, "S1USDT", saved, NOW + timedelta(minutes=5))
        lost = {"startAt": iso(datetime.fromtimestamp(start / 1000, timezone.utc)),
                "endAt": iso(datetime.fromtimestamp((start + STEP) / 1000, timezone.utc))}
        self.assertEqual(coverage["historyTruncated"], lost)
        self.assertEqual(coverage["agedOutMissing"], [lost])
        self.assertFalse(coverage["agedOutMissingTruncated"])
        for i in range(2, 290):
            saved, _, _, coverage = _series(provider, "S1USDT", saved, NOW + timedelta(minutes=5 * i))
        self.assertEqual(coverage["historyTruncated"], lost)
        self.assertEqual(coverage["agedOutMissing"], [lost])
        self.assertEqual(coverage["contiguousThrough"], lost["startAt"])

    def test_pending_rotation_does_not_starve_later_ids(self):
        class NoMatch(Provider):
            def get(self, root, path, params=None):
                if path.endswith("/tickers"):
                    self.calls.append((root, path, params))
                    return {"tickers": []}
                return super().get(root, path, params)
        provider = NoMatch()
        state = {"signals": [{"id": f"coin-{i}", "market": None, "quote": None}
                             for i in range(1, 106)]}
        for i in range(105):
            intervals(provider, [], state, NOW + timedelta(minutes=5 * i))
        visited = {path.split("/")[2] for _, path, _ in provider.calls if path.endswith("/tickers")}
        self.assertEqual(visited, {f"coin-{i}" for i in range(1, 106)})
        self.assertLessEqual(len(state["observations"]["markets"]), 1100)

    def test_full_mapped_report_and_gap_detail_fit_public_limit(self):
        rows, cov = collect(Pages(pages()), NOW)
        cache = {f"coin-{i}": {"checkedAt": iso(NOW), "market": {
            "exchange": "binance", "symbol": f"S{i}USDT", "base": f"S{i}", "quote": "USDT",
            "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in range(1, 1001)}
        state = {"observations": {"markets": cache}}
        found = intervals(Provider(), rows, state, NOW)
        report, _ = build(rows, cov, found, None, NOW)
        report["coverage"]["observationCollection"] = {"marketIdentitySource": "coingecko-binance-ticker"}
        bars = public_observations(report)
        self.assertLess(len(encoded(report)), MAX_REPORT_BYTES)
        self.assertLess(len(encoded(bars)), MAX_REPORT_BYTES)
        self.assertEqual(len(bars["assets"]), 100)
        self.assertEqual(report["coverage"]["observationCollection"]["barCoverageFile"],
                         "spot-discovery-bars.json")

    def test_collision_and_rate_limit_never_infer_mapping(self):
        provider = Provider()
        market = {"exchange": "binance", "symbol": "S1USDT", "base": "S1", "quote": "USDT",
                  "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}
        state = {"observations": {"markets": {
            "coin-1": {"checkedAt": iso(NOW), "market": market},
            "coin-2": {"checkedAt": iso(NOW), "market": market}}}}
        self.assertEqual(intervals(provider, [row(1), row(2)], state, NOW), {})
        provider.limit = True
        state = {}
        found = intervals(provider, [row(i) for i in range(1, 10)], state, NOW)
        self.assertEqual(found, {})
        self.assertEqual(sum(p.endswith("/tickers") for _, p, _ in provider.calls), 1)

    def test_outage_retains_last_publication(self):
        with patch("publish_spot_discovery.snapshot", return_value=("old", ("s", "r"), {"updatedAt": iso(NOW)})), \
                patch("publish_spot_discovery.collect", return_value=([], {"status": "unavailable"})), \
                patch("publish_spot_discovery.commit_files") as commit:
            with self.assertRaisesRegex(SourceUnavailable, "previous publication retained"):
                run("owner/repo")
            commit.assert_not_called()
        with patch("publish_spot_discovery.snapshot", return_value=("old", None, None)), \
                patch("publish_spot_discovery.collect", return_value=([], {"status": "unavailable"})), \
                self.assertRaisesRegex(SourceUnavailable, "no prior publication"):
            run("owner/repo")

    def test_large_bounded_state_commits_or_fails_before_publication(self):
        end = int(NOW.timestamp() * 1000)
        bars = [[end - i * STEP, 100000.123456, 100001.123456, 99999999.123456]
                for i in range(1, HORIZON + 1)]
        state = {"schemaVersion": 1, "assets": {}, "signals": [], "baselineAt": None,
                 "observations": {"series": {f"coin-{i}": {"symbol": f"S{i}USDT", "bars": bars}
                                            for i in range(200)}}}
        coverage = {"capabilities": {}}
        report = {"schemaVersion": 1, "observedAt": iso(NOW), "coverage": coverage, "assets": []}
        with patch("publish_spot_discovery.snapshot", return_value=("old", None, None)), \
                patch("publish_spot_discovery.collect", return_value=([row(1)], coverage)), \
                patch("publish_spot_discovery.intervals", return_value={}), \
                patch("publish_spot_discovery.build", return_value=(report, state)), \
                patch("publish_spot_discovery.tree_entries", return_value={}), \
                patch("publish_spot_discovery.commit_files", return_value="commit") as commit:
            self.assertEqual(run("owner/repo"), "commit")
            data = commit.call_args.args[2]
            self.assertIn("spot-discovery-state.json.gz", data)
            self.assertLess(sum(4 * ((len(v) + 2) // 3) for v in data.values()), 8_000_000)
            commit.reset_mock()
            with patch("publish_spot_discovery.MAX_COMMIT_INPUT_BYTES", 1000):
                with self.assertRaisesRegex(ValueError, "commit payload"):
                    run("owner/repo")
            commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()

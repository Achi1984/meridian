import copy
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spot_discovery import BINANCE, CG, RateLimited, iso
from spot_observations import HORIZON, OKX, STEP, _bulk_okx, _market, _okx_market, _series, intervals
from publish_spot_discovery import (MAX_REPORT_BYTES, SourceUnavailable, encoded, observation_summary,
                                    okx_page_experiment_enabled, public_observations, run)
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
        self.now = NOW

    def get(self, root, path, params=None):
        self.calls.append((root, path, params))
        if path == "/exchangeInfo":
            return {"symbols": [{"symbol": f"S{i}USDT", "baseAsset": f"S{i}",
                                 "quoteAsset": "USDT", "status": "TRADING",
                                 "isSpotTradingAllowed": True} for i in range(1, 1001)]}
        if path.endswith("/tickers"):
            if self.limit:
                raise RateLimited("limited")
            number = path.split("/")[2].split("-")[1]
            return {"tickers": [{"coin_id": f"coin-{number}", "target_coin_id": "tether",
                                 "last_fetch_at": iso(self.now), "base": f"S{number}", "target": "USDT",
                                 "market": {"identifier": "binance"},
                                 "is_stale": False, "is_anomaly": False}]}
        if path == "/ticker/price":
            return [{"symbol": f"S{i}USDT", "price": str(i)} for i in range(1, 1001)]
        if path == "/klines":
            if self.klines is not None:
                return copy.deepcopy(self.klines)
            return [candle(t) for t in range(params["startTime"], params["endTime"] + 1, STEP)]
        raise AssertionError(path)


class OKXProvider(Provider):
    def __init__(self):
        super().__init__()
        self.fail_binance = True
        self.tickers = None
        self.okx_rows = None

    def get(self, root, path, params=None):
        if root == BINANCE and self.fail_binance:
            self.calls.append((root, path, params))
            raise HTTPError("https://example.invalid", 451, "blocked", {}, None)
        if root == CG and path == "/exchanges/okex/tickers":
            self.calls.append((root, path, params))
            return {"tickers": getattr(self, "bulk", [])}
        if root == CG and path.endswith("/tickers"):
            self.calls.append((root, path, params))
            number = path.split("/")[2].split("-")[1]
            return {"tickers": self.tickers if self.tickers is not None else [
                {"coin_id": f"coin-{number}", "target_coin_id": "tether", "last_fetch_at": iso(NOW),
                 "base": f"S{number}", "target": "USDT", "market": {"identifier": "okex"},
                 "is_stale": False, "is_anomaly": False}]}
        if root == OKX:
            self.calls.append((root, path, params))
            if path == "/public/instruments":
                return {"code": "0", "data": [{"instType": "SPOT", "state": "live",
                        "instId": f"S{i}-USDT", "baseCcy": f"S{i}", "quoteCcy": "USDT"}
                        for i in range(1, 101)]}
            if path == "/market/tickers":
                return {"code": "0", "data": [{"instId": "S1-USDT", "last": "9",
                        "ts": str(int(NOW.timestamp() * 1000))}]}
            if path == "/market/history-candles":
                end = int(NOW.timestamp() * 1000)
                bars = self.okx_rows if self.okx_rows is not None else [
                    [str(t), "10", "12", "9", "11", "2", "3", "50", "1"]
                    for t in range(end - HORIZON * STEP, end, STEP)]
                return {"code": "0", "data": sorted(
                    [r for r in bars if int(r[0]) < int(params["after"])],
                    key=lambda r: int(r[0]), reverse=True)[:100]}
        return super().get(root, path, params)


class DualProvider(OKXProvider):
    def __init__(self):
        super().__init__()
        self.fail_binance = False

    def get(self, root, path, params=None):
        if root == CG and path == "/exchanges/okex/tickers":
            self.calls.append((root, path, params))
            return {"tickers": getattr(self, "bulk", [])}
        if root == CG and path.endswith("/tickers"):
            self.calls.append((root, path, params))
            num = path.split("/")[2].split("-")[1]
            return {"tickers": [{"coin_id": f"coin-{num}", "target_coin_id": "tether",
                    "last_fetch_at": iso(NOW), "base": f"S{num}", "target": "USDT",
                    "market": {"identifier": venue}, "is_stale": False, "is_anomaly": False}
                    for venue in ("binance", "okex")]}
        return super().get(root, path, params)


class PagedOKXProvider(OKXProvider):
    def __init__(self, pages):
        super().__init__()
        self.bulk_pages = pages
        self.tickers = []
        self.fail_bulk_page = None
        self.fail_instruments = False

    def get(self, root, path, params=None):
        if root == CG and path == "/exchanges/okex/tickers":
            self.calls.append((root, path, params))
            page = params["page"]
            if self.fail_bulk_page == page:
                raise HTTPError("https://example.invalid", 429, "quota", {}, None)
            return {"tickers": [
                {"coin_id": ident, "base": base, "target": "USDT",
                 "target_coin_id": "tether", "market": {"identifier": "okex"},
                 "is_stale": False, "is_anomaly": False, "last_fetch_at": iso(NOW)}
                for ident, base in self.bulk_pages.get(page, [])]}
        if root == OKX and path == "/public/instruments":
            self.calls.append((root, path, params))
            if self.fail_instruments:
                raise HTTPError("https://example.invalid", 403, "blocked", {}, None)
            return {"code": "0", "data": [
                {"instType": "SPOT", "state": "live", "instId": f"S{i}-USDT",
                 "baseCcy": f"S{i}", "quoteCcy": "USDT"} for i in range(1, 1001)]}
        return super().get(root, path, params)


class ObservationTests(unittest.TestCase):
    def test_base_identity_is_required_for_both_venues_and_bulk(self):
        btc = {"coin_id": "bitcoin", "base": "BTC", "target": "USDT", "target_coin_id": "tether",
               "market": {"identifier": "okex"}, "is_stale": False, "is_anomaly": False,
               "last_fetch_at": iso(NOW)}
        okx = {"BTC-USDT": {"baseCcy": "BTC", "quoteCcy": "USDT"}}
        binance = {"BTCUSDT": {"baseAsset": "BTC", "quoteAsset": "USDT"}}
        self.assertIsNotNone(_okx_market({"tickers": [btc]}, okx, NOW, "bitcoin"))
        binance_row = {**btc, "market": {"identifier": "binance"}}
        self.assertIsNotNone(_market({"tickers": [binance_row]}, binance, NOW, "bitcoin"))
        invalid = [
            ({**btc}, "tether"),
            ({**btc, "base": "USDT", "target": "BTC", "coin_id": "tether",
              "target_coin_id": "bitcoin"}, "tether"),
            ({**btc, "coin_id": None}, "bitcoin"),
            ({**btc, "target_coin_id": None}, "bitcoin"),
            ({**btc, "target_coin_id": "other"}, "bitcoin"),
            ({**btc, "last_fetch_at": iso(NOW - timedelta(hours=2, seconds=1))}, "bitcoin"),
            ({**btc, "last_fetch_at": iso(NOW + timedelta(seconds=1))}, "bitcoin"),
            ({**btc, "is_anomaly": True}, "bitcoin"),
            ({**btc, "base": "ETH"}, "bitcoin"),
        ]
        for ticker, ident in invalid:
            with self.subTest(ticker=ticker, ident=ident):
                self.assertIsNone(_okx_market({"tickers": [ticker]}, okx, NOW, ident))
                self.assertIsNone(_market({"tickers": [{**ticker, "market": {"identifier": "binance"}}]},
                                          binance, NOW, ident))
        # A live instrument with a matching ID still cannot contradict the ranked base.
        self.assertIsNone(_okx_market({"tickers": [btc]}, okx, NOW, "bitcoin", "ETH"))
        self.assertIsNone(_market({"tickers": [binance_row]}, binance, NOW, "bitcoin", "ETH"))
        quote_claim = {**btc, "coin_id": "tether"}
        self.assertEqual(_bulk_okx({"tickers": [btc, quote_claim]}, NOW), [("bitcoin", "BTC")])

    def test_genuine_base_identity_collision_stays_closed(self):
        provider = PagedOKXProvider({1: [("bitcoin", "S1"), ("other-bitcoin", "S1")]})
        found = intervals(provider, [{"id": "bitcoin", "symbol": "s1", "market_cap_rank": 1},
                                     {"id": "other-bitcoin", "symbol": "s1", "market_cap_rank": 2},
                                     *[row(i) for i in (101, 501, 502)]], {}, NOW)
        self.assertNotIn("bitcoin", found)
        self.assertNotIn("other-bitcoin", found)

    def test_stale_identity_evidence_is_retried_on_next_slot(self):
        provider, state = OKXProvider(), {}
        ticker = {"coin_id": "coin-1", "base": "S1", "target": "USDT", "target_coin_id": "tether",
                  "market": {"identifier": "okex"}, "is_stale": False, "is_anomaly": False,
                  "last_fetch_at": iso(NOW - timedelta(hours=3))}
        provider.tickers = [ticker]
        self.assertEqual(intervals(provider, [row(1)], state, NOW), {})
        self.assertTrue(state["observations"]["markets"]["coin-1"]["retryStale"])
        ticker["last_fetch_at"] = iso(NOW + timedelta(minutes=5))
        found = intervals(provider, [row(1)], state, NOW + timedelta(minutes=5))
        self.assertEqual(found["coin-1"]["market"]["symbol"], "S1-USDT")
        self.assertEqual(sum(root == CG for root, _, _ in provider.calls), 2)

    def test_okx_fallback_closed_bars_quote_and_provenance(self):
        provider, state = OKXProvider(), {}
        found = intervals(provider, [row(1)], state, NOW)
        result = found["coin-1"]
        self.assertEqual(result["market"]["identitySource"], "coingecko-okex-ticker")
        cg_call = next(params for root, path, params in provider.calls if root == CG and path.endswith("/tickers"))
        self.assertEqual(cg_call["exchange_ids"], "binance,okex")
        self.assertEqual(result["quote"], {"price": 9, "currency": "USDT",
                                          "observedAt": iso(NOW), "source": "okx-eea-tickers"})
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["barCoverage"]["storedBars"], HORIZON)
        self.assertEqual(result["fifteenMinute"]["volumeQuote"], 150)
        for key in ("fiveMinute", "fifteenMinute"):
            interval = result[key]
            self.assertEqual((interval["exchange"], interval["symbol"], interval["quoteCurrency"], interval["source"]),
                             ("okx", "S1-USDT", "USDT", "okx-eea-history-candles"))
            for bar in interval["bars"]:
                for field in ("quoteCurrency", "source"):
                    self.assertEqual(bar[field], interval[field])
        stats = state["observations"]["diagnostics"]
        self.assertEqual(stats["sources"]["binance"]["http"], {"451": 1})
        self.assertEqual(stats["top100"], {"ranked": 1, "eligible": 1, "attempted": 1, "observed": 1})

    def test_okx_identity_and_metadata_are_both_required(self):
        for ticker in (
            {"base": "S1", "target": "USDT", "market": {"identifier": "other"},
             "is_stale": False, "is_anomaly": False},
            {"base": "S99", "target": "USDT", "market": {"identifier": "okex"},
             "is_stale": False, "is_anomaly": False},
            {"base": "S1", "target": "USDT", "market": {"identifier": "okex"},
             "is_stale": True, "is_anomaly": False},
            {"base": "S1", "target": "USDT", "market": {"identifier": "okx"},
             "is_stale": False, "is_anomaly": False},
        ):
            ticker.update(coin_id="coin-1", target_coin_id="tether", last_fetch_at=iso(NOW))
            provider = OKXProvider()
            provider.tickers = [ticker]
            if ticker["base"] == "S99":
                ticker["base"] = "NOTLISTED"
            state = {}
            self.assertEqual(intervals(provider, [row(1)], state, NOW), {})
            self.assertEqual(state["observations"]["diagnostics"]["sources"]["okx"]["mappingMissing"], 1)

    def test_okx_unconfirmed_gap_stale_and_no_mixed_history(self):
        provider = OKXProvider()
        end = int(NOW.timestamp() * 1000)
        provider.okx_rows = [[str(end - i * STEP), "10", "12", "9", "11", "2", "3", "50",
                              "0" if i == 2 else "1"] for i in (1, 2, 3)]
        old = {"symbol": "S1-USDT", "exchange": "binance", "quote": "USDT",
               "bars": [[end - 2 * STEP, 10, 11, 50]], "watermark": end}
        saved, five, fifteen, coverage = _series(provider, "S1-USDT", old, NOW, "okx")
        self.assertEqual(len(saved["bars"]), 2)
        self.assertIsNotNone(five)
        self.assertIsNone(fifteen)
        self.assertTrue(coverage["missing"])
        provider.okx_rows = [[str(end - 4 * STEP), "10", "12", "9", "11", "2", "3", "50", "1"]]
        _, five, fifteen, _ = _series(provider, "S1-USDT", {}, NOW, "okx")
        self.assertIsNone(five)
        self.assertIsNone(fifteen)

    def test_mapping_rotation_prioritizes_rank_bands_and_does_not_starve(self):
        provider, state = OKXProvider(), {}
        assets = [row(i) for i in range(101, 111)] + [row(i) for i in range(1, 5)]
        intervals(provider, assets, state, NOW)
        calls = [p.split("/")[2] for root, p, _ in provider.calls if root == CG]
        self.assertEqual(calls, ["okex", "coin-1", "coin-2", "coin-101"])
        for i in range(1, 6):
            intervals(provider, assets, state, NOW + timedelta(minutes=5 * i))
        visited = {p.split("/")[2] for root, p, _ in provider.calls if root == CG and p.startswith("/coins/")}
        self.assertEqual(visited, {r["id"] for r in assets})

    def test_pilot_preserves_top100_and_rotates_one_verified_lower_rank(self):
        provider, state = Provider(), {}
        state["observations"] = {"markets": {
            f"coin-{i}": {"checkedAt": iso(NOW), "market": {
                "exchange": "binance", "symbol": f"S{i}USDT", "base": f"S{i}", "quote": "USDT",
                "baseCoinId": f"coin-{i}", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in (1, 101, 102)}}
        assets = [row(1), row(101), row(102)]
        first = intervals(provider, assets, state, NOW)
        first_candles = [params["symbol"] for _, path, params in provider.calls if path == "/klines"]
        self.assertEqual(first_candles, ["S1USDT", "S101USDT"])
        self.assertEqual(first["coin-1"]["status"], "available")
        self.assertEqual(first["coin-101"]["status"], "available")
        self.assertEqual(first["coin-102"]["reason"], "pilot_capacity")
        diag = state["observations"]["diagnostics"]
        self.assertEqual(diag["top100"]["observed"], 1)
        self.assertEqual(diag["pilot101To1000"]["attempted"], 1)
        self.assertEqual(diag["pilot101To1000"]["observed"], 1)

        intervals(provider, assets, state, NOW + timedelta(minutes=5))
        all_candles = [params["symbol"] for _, path, params in provider.calls if path == "/klines"]
        self.assertEqual(all_candles, ["S1USDT", "S101USDT", "S1USDT", "S102USDT"])

    def test_pilot_alternates_mapped_bands_and_does_not_repeat_a_slot(self):
        state = {"observations": {"markets": {
            f"coin-{i}": {"checkedAt": iso(NOW), "market": {
                "exchange": "binance", "symbol": f"S{i}USDT", "base": f"S{i}", "quote": "USDT",
                "baseCoinId": f"coin-{i}", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in (101, 501)}}}
        provider = Provider()
        assets = [row(101), row(501)]

        intervals(provider, assets, state, NOW)
        first_calls = [params["symbol"] for _, path, params in provider.calls if path == "/klines"]
        self.assertEqual(first_calls, ["S101USDT"])
        first_bands = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]
        self.assertEqual((first_bands["top500"]["attempted"], first_bands["top1000"]["attempted"]), (1, 0))

        provider.calls.clear()
        retried = intervals(provider, assets, state, NOW)
        self.assertFalse(any(path == "/klines" for _, path, _ in provider.calls))
        self.assertEqual(retried["coin-101"]["reason"], "already_attempted_this_slot")

        provider.calls.clear()
        second = intervals(provider, assets, state, NOW + timedelta(minutes=5))
        second_calls = [params["symbol"] for _, path, params in provider.calls if path == "/klines"]
        self.assertEqual(second_calls, ["S501USDT"])
        bands = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]
        self.assertEqual((bands["top500"]["mapped"], bands["top500"]["eligible"],
                          bands["top500"]["attempted"], bands["top500"]["observed"]), (1, 1, 0, 0))
        self.assertEqual((bands["top1000"]["mapped"], bands["top1000"]["eligible"],
                          bands["top1000"]["attempted"], bands["top1000"]["observed"]), (1, 1, 1, 1))
        self.assertEqual(second["coin-101"]["reason"], "band_rotation")
        self.assertEqual(bands["top500"]["reasons"], {"band_rotation": 1})

    def test_pilot_uses_available_band_and_reports_unmapped_band(self):
        class NoMatch(Provider):
            def get(self, root, path, params=None):
                if root == CG and path.endswith("/tickers"):
                    self.calls.append((root, path, params))
                    return {"tickers": []}
                return super().get(root, path, params)

        state = {"observations": {"markets": {
            "coin-501": {"checkedAt": iso(NOW), "market": {
                "exchange": "binance", "symbol": "S501USDT", "base": "S501", "quote": "USDT",
                "baseCoinId": "coin-501", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}}}}
        found = intervals(NoMatch(), [row(101), row(501)], state, NOW)
        self.assertEqual(found["coin-501"]["status"], "available")
        bands = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]
        self.assertEqual((bands["top500"]["ranked"], bands["top500"]["mapped"],
                          bands["top500"]["eligible"], bands["top500"]["empty"]), (1, 0, 0, False))
        self.assertEqual(bands["top500"]["reasons"], {"no_verified_market": 1})
        self.assertEqual((bands["top1000"]["attempted"], bands["top1000"]["observed"]), (1, 1))

    def test_pilot_prioritizes_watchlist_and_reports_outages_and_ambiguity(self):
        cache = {f"coin-{i}": {"checkedAt": iso(NOW), "market": {
            "exchange": "binance", "symbol": f"S{i}USDT", "base": f"S{i}", "quote": "USDT",
            "baseCoinId": f"coin-{i}", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in (101, 102)}
        state = {"observations": {"markets": cache}, "watchlist": {
            "coin-102": {"expiresAt": iso(NOW + timedelta(days=1))}}}
        provider = Provider()
        found = intervals(provider, [row(101), row(102)], state, NOW)
        candle_symbols = [params["symbol"] for _, path, params in provider.calls if path == "/klines"]
        self.assertEqual(candle_symbols, ["S102USDT"])
        self.assertEqual(found["coin-101"]["reason"], "watch_priority")
        self.assertEqual(found["coin-102"]["status"], "available")

        cross_band = {"observations": {"markets": {
            f"coin-{i}": {"checkedAt": iso(NOW), "market": {
                "exchange": "binance", "symbol": f"S{i}USDT", "base": f"S{i}", "quote": "USDT",
                "baseCoinId": f"coin-{i}", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in (101, 501)}}, "watchlist": {
                "coin-501": {"expiresAt": iso(NOW + timedelta(days=1))}}}
        cross_band_provider = Provider()
        cross_band_found = intervals(cross_band_provider, [row(101), row(501)], cross_band, NOW)
        cross_band_calls = [params["symbol"] for _, path, params in cross_band_provider.calls
                            if path == "/klines"]
        self.assertEqual(cross_band_calls, ["S101USDT"])
        self.assertEqual(cross_band_found["coin-501"]["reason"], "band_rotation")
        cross_band_provider.calls.clear()
        intervals(cross_band_provider, [row(101), row(501)], cross_band, NOW + timedelta(minutes=5))
        self.assertEqual([p["symbol"] for _, path, p in cross_band_provider.calls
                          if path == "/klines"], ["S501USDT"])

        class CandleOutage(Provider):
            def get(self, root, path, params=None):
                if path == "/klines":
                    self.calls.append((root, path, params))
                    raise HTTPError("https://example.invalid", 503, "unavailable", {}, None)
                return super().get(root, path, params)
        outage_state = {"observations": {"markets": {"coin-101": cache["coin-101"]}}}
        outage = intervals(CandleOutage(), [row(101)], outage_state, NOW)
        self.assertEqual(outage["coin-101"]["reason"], "provider_unavailable")
        self.assertEqual(outage_state["observations"]["diagnostics"]["pilot101To1000"]["attempted"], 1)
        self.assertEqual(outage_state["observations"]["diagnostics"]["pilot101To1000"]["observed"], 0)

        ambiguous_state = {"observations": {"markets": {"coin-101": cache["coin-101"]}}}
        ambiguous = intervals(Provider(), [{**row(101), "_ambiguousRankOrId": True}], ambiguous_state, NOW)
        self.assertEqual(ambiguous["coin-101"]["reason"], "ambiguous_rank_or_id")
        self.assertIsNone(ambiguous["coin-101"]["market"])

        limited = Provider()
        limited.limit = True
        no_market = intervals(limited, [row(101)], {}, NOW)
        self.assertEqual(no_market["coin-101"]["reason"], "no_verified_market")
        self.assertEqual(no_market["coin-101"]["status"], "unavailable")

    def test_signalled_mapping_precedes_lower_cursor_without_displacing_top(self):
        state = {"observations": {"cursor": 2},
                 "watchlist": {"coin-701": {"expiresAt": iso(NOW + timedelta(days=1))}}}
        provider = Provider()
        intervals(provider, [row(i) for i in (1, 2, 101, 501, 701, 801)], state, NOW)
        per_coin = [path.split("/")[2] for root, path, _ in provider.calls
                    if root == CG and path.startswith("/coins/")]
        self.assertEqual(per_coin[:3], ["coin-1", "coin-2", "coin-701"])
        self.assertLessEqual(len(per_coin), 4)
        counts = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]
        self.assertEqual((counts["top500"]["attempted"], counts["top1000"]["attempted"]), (0, 1))

    def test_pilot_reports_venue_quota_when_top_market_consumes_last_attempt(self):
        class Quota(Provider):
            def get(self, root, path, params=None):
                if path == "/klines":
                    raise HTTPError("https://example.invalid", 429, "quota", {}, None)
                return super().get(root, path, params)
        state = {}
        result = intervals(Quota(), [row(1), row(101)], state, NOW)
        self.assertEqual(result["coin-101"]["reason"], "rate_limited")
        self.assertFalse(state["observations"]["diagnostics"]["deadlineReached"])
        self.assertEqual(state["observations"]["diagnostics"]["pilot101To1000"]["attempted"], 0)

    def test_bounded_bulk_identity_cache_and_ambiguous_external_owners(self):
        provider = OKXProvider()
        def ticker(n, **overrides):
            return {"coin_id": f"coin-{n}", "base": f"S{n}", "market": {"identifier": "okex"},
                    "target": "USDT", "target_coin_id": "tether", "is_stale": False,
                    "is_anomaly": False, "last_fetch_at": iso(NOW), **overrides}
        provider.bulk = [ticker(n) for n in range(1, 13)] + [
            ticker(8, coin_id="outside-ranking"), ticker(13, target_coin_id="wrong-stablecoin"),
            ticker(14, last_fetch_at=iso(NOW - timedelta(days=1))), ticker(15, is_anomaly=True),
            ticker(16, market={"identifier": "other"}), ticker(17, base="S9000"),
            ticker(18, coin_id="coin-9")]
        provider.tickers = []
        assets, state = [row(i) for i in range(1, 19)], {}
        first = intervals(provider, assets, state, NOW)
        self.assertEqual(set(first), {f"coin-{i}" for i in range(1, 13) if i not in (8, 9)})
        self.assertTrue(all(v["status"] == "available" for v in first.values()))
        self.assertEqual(first["coin-1"]["market"]["identitySource"], "coingecko-okex-bulk")
        self.assertLessEqual(sum(root == CG for root, _, _ in provider.calls), 4)
        later = intervals(provider, assets, state, NOW + timedelta(minutes=5))
        self.assertEqual(later["coin-1"]["market"]["observedAt"], iso(NOW))
        self.assertEqual(sum(p == "/exchanges/okex/tickers" for _, p, _ in provider.calls), 1)
        provider.bulk = []
        self.assertEqual(intervals(provider, assets, state, NOW + timedelta(days=4)), {})

    def test_bulk_page_experiment_cold_start_and_legacy_migration(self):
        assets = [row(i) for i in range(101, 106)]
        provider, state = PagedOKXProvider({1: [("coin-101", "S101")], 2: []}), {}
        intervals(provider, assets, state, NOW, okx_page_experiment=True)
        bulk_calls = [params for root, path, params in provider.calls
                      if root == CG and path == "/exchanges/okex/tickers"]
        self.assertEqual([call["page"] for call in bulk_calls], [1])
        intervals(provider, assets, state, NOW + timedelta(minutes=10), okx_page_experiment=True)
        self.assertEqual(len([p for r, p, _ in provider.calls if p == "/exchanges/okex/tickers"]), 1)
        page1_at = state["observations"]["okxBulkPages"]["1"]["observedAt"]
        intervals(provider, assets, state, NOW + timedelta(minutes=31), okx_page_experiment=True)
        bulk_calls = [params for root, path, params in provider.calls
                      if root == CG and path == "/exchanges/okex/tickers"]
        self.assertEqual([call["page"] for call in bulk_calls], [1, 2])
        pages = state["observations"]["okxBulkPages"]
        self.assertEqual(pages["1"]["observedAt"], page1_at)
        self.assertEqual(set(pages), {"1", "2"})

        legacy = {"checkedAt": iso(NOW), "observedAt": iso(NOW),
                  "pairs": [["coin-101", "S101"]]}
        state = {"observations": {"okxBulkPage": legacy}}
        provider = PagedOKXProvider({1: [], 2: []})
        intervals(provider, assets, state, NOW + timedelta(minutes=10), okx_page_experiment=True)
        observations = state["observations"]
        self.assertNotIn("okxBulkPage", observations)
        self.assertEqual(observations["okxBulkPages"]["1"]["pairs"], [("coin-101", "S101")])
        self.assertEqual(observations["okxBulkNextPage"], 2)
        self.assertEqual(observations["okxBulkPages"]["1"]["observedAt"], iso(NOW))
        intervals(provider, assets, state, NOW + timedelta(minutes=31), okx_page_experiment=True)
        self.assertEqual([params["page"] for root, path, params in provider.calls
                          if root == CG and path == "/exchanges/okex/tickers"], [2])
        self.assertEqual(observations["okxBulkPages"]["1"]["observedAt"], iso(NOW))

    def test_page_two_verified_increment_is_deduplicated_and_published(self):
        pages = {
            "1": {"checkedAt": iso(NOW - timedelta(minutes=10)),
                  "observedAt": iso(NOW - timedelta(minutes=10)),
                  "pairs": [["coin-101", "S101"]]},
            "2": {"checkedAt": iso(NOW - timedelta(minutes=10)),
                  "observedAt": iso(NOW - timedelta(minutes=10)),
                  "pairs": [["coin-101", "S101"], ["coin-111", "S111"],
                            ["coin-576", "S576"], ["coin-577", "S577"]]},
        }
        existing = {"exchange": "okx", "symbol": "S577-USDT", "base": "S577",
                    "quote": "USDT", "identitySource": "coingecko-okex-ticker",
                    "baseCoinId": "coin-577", "observedAt": iso(NOW - timedelta(minutes=5))}
        state = {"observations": {"okxBulkPages": pages, "okxBulkSlotAt": iso(NOW - timedelta(minutes=10)),
                                  "okxBulkNextPage": 1, "markets": {"coin-577": {
                                      "checkedAt": iso(NOW - timedelta(minutes=5)), "market": existing,
                                      "candidates": [existing], "venues": ["okx"], "mappingVersion": 2}}}}
        assets = [row(i) for i in (101, 111, 576, 577, 578)]
        found = intervals(PagedOKXProvider({}), assets, state, NOW, okx_page_experiment=True)
        self.assertEqual(found["coin-111"]["market"]["symbol"], "S111-USDT")
        self.assertEqual(found["coin-576"]["market"]["symbol"], "S576-USDT")
        diag = state["observations"]["diagnostics"]["okxPageExperiment"]
        self.assertEqual(diag["page2Verified"], 4)
        self.assertEqual(diag["incrementalVerified"], 2)
        self.assertEqual(diag["incrementalVerifiedByBand"], {
            "top500": {"page2Verified": 2, "incrementalVerified": 1},
            "top1000": {"page2Verified": 2, "incrementalVerified": 1}})
        summary = observation_summary(assets, found, state, NOW)
        self.assertEqual(summary["diagnostics"]["okxPageExperiment"], diag)
        self.assertLess(len(encoded(summary)), MAX_REPORT_BYTES)

    def test_page_collisions_include_external_owners_and_duplicates_are_safe(self):
        assets = [row(i) for i in (101, 111, 112, 113, 114)]
        cached_pages = {
            "1": {"observedAt": iso(NOW), "pairs": [["coin-101", "S101"]]},
            "2": {"observedAt": iso(NOW),
                  "pairs": [["coin-101", "S101"], ["coin-111", "S111"]]},
        }
        state = {"observations": {"okxBulkPages": cached_pages,
                                  "okxBulkSlotAt": iso(NOW), "okxBulkNextPage": 1}}
        found = intervals(PagedOKXProvider({}), assets, state, NOW, okx_page_experiment=True)
        self.assertEqual(found["coin-101"]["market"]["symbol"], "S101-USDT")
        self.assertEqual(found["coin-111"]["market"]["symbol"], "S111-USDT")
        self.assertEqual(state["observations"]["diagnostics"]["bulkOKX"]["ambiguousSymbols"], 0)

        cached_pages["1"]["pairs"].append(["outside-ranking", "S111"])
        state = {"observations": {"okxBulkPages": cached_pages,
                                  "okxBulkSlotAt": iso(NOW), "okxBulkNextPage": 1}}
        found = intervals(PagedOKXProvider({}), assets, state, NOW, okx_page_experiment=True)
        self.assertIsNone(found["coin-111"]["market"])
        self.assertEqual(state["observations"]["diagnostics"]["bulkOKX"]["ambiguousSymbols"], 1)
        self.assertEqual(state["observations"]["diagnostics"]["okxPageExperiment"]["page2Verified"], 1)

    def test_page_experiment_requires_live_instruments_and_retains_then_expires_429_data(self):
        assets = [row(i) for i in (101, 111, 576, 577, 578)]
        fresh_pages = {
            "1": {"checkedAt": iso(NOW - timedelta(minutes=31)), "observedAt": iso(NOW),
                  "pairs": [["coin-101", "S101"]]},
            "2": {"checkedAt": iso(NOW - timedelta(minutes=31)), "observedAt": iso(NOW - timedelta(hours=1)),
                  "pairs": [["coin-576", "S576"]]},
        }
        state = {"observations": {"okxBulkPages": copy.deepcopy(fresh_pages),
                                  "okxBulkSlotAt": iso(NOW - timedelta(minutes=31)),
                                  "okxBulkNextPage": 2}}
        provider = PagedOKXProvider({})
        provider.fail_bulk_page = 2
        found = intervals(provider, assets, state, NOW, okx_page_experiment=True)
        self.assertEqual(found["coin-576"]["market"]["symbol"], "S576-USDT")
        self.assertEqual(state["observations"]["okxBulkPages"]["2"]["observedAt"],
                         iso(NOW - timedelta(hours=1)))
        self.assertEqual(state["observations"]["diagnostics"]["bulkOKX"]["page"], 2)

        state["observations"]["okxBulkPages"]["2"]["observedAt"] = iso(NOW - timedelta(days=4))
        state["observations"]["okxBulkSlotAt"] = iso(NOW - timedelta(minutes=31))
        state["observations"]["okxBulkNextPage"] = 2
        found = intervals(provider, assets, state, NOW, okx_page_experiment=True)
        self.assertIsNone(found["coin-576"]["market"])
        self.assertEqual(state["observations"]["okxBulkPages"]["2"]["observedAt"],
                         iso(NOW - timedelta(days=4)))

        blocked = PagedOKXProvider({})
        blocked.fail_instruments = True
        state = {"observations": {"okxBulkPages": {
            "1": {"observedAt": iso(NOW), "pairs": []},
            "2": {"observedAt": iso(NOW), "pairs": [["coin-576", "S576"]]}},
            "okxBulkSlotAt": iso(NOW), "okxBulkNextPage": 1}}
        found = intervals(blocked, assets, state, NOW, okx_page_experiment=True)
        self.assertIsNone(found["coin-576"]["market"])
        self.assertEqual(state["observations"]["diagnostics"]["okxPageExperiment"]["page2Verified"], 0)

    def test_page_experiment_is_default_off_and_keeps_page_one_baseline(self):
        provider, state = PagedOKXProvider({1: [("coin-101", "S101")], 2: []}), {}
        intervals(provider, [row(i) for i in range(101, 106)], state, NOW)
        requests = [(params["page"]) for root, path, params in provider.calls
                    if root == CG and path == "/exchanges/okex/tickers"]
        self.assertEqual(requests, [1])
        self.assertIn("okxBulkPage", state["observations"])
        self.assertNotIn("okxBulkPages", state["observations"])
        self.assertNotIn("okxPageExperiment", state["observations"]["diagnostics"])

        state = {"observations": {"okxBulkPages": {"1": {}, "2": {}},
                                  "okxBulkNextPage": 2, "okxBulkSlotAt": iso(NOW)}}
        provider = PagedOKXProvider({1: [], 2: []})
        intervals(provider, [row(i) for i in range(101, 106)], state, NOW)
        self.assertIn("okxBulkPage", state["observations"])
        self.assertNotIn("okxBulkPages", state["observations"])
        self.assertFalse(any(path == "/exchanges/okex/tickers" for _, path, _ in provider.calls))

    def test_disabling_two_pages_keeps_page_one_age_and_request_cadence(self):
        cached_at = iso(NOW - timedelta(hours=1))
        state = {"observations": {"okxBulkPages": {
            "1": {"observedAt": cached_at, "pairs": [["coin-101", "S101"]]},
            "2": {"observedAt": iso(NOW), "pairs": [["coin-111", "S111"]]}},
            "okxBulkNextPage": 1, "okxBulkSlotAt": iso(NOW)}}
        provider = PagedOKXProvider({1: [], 2: []})
        assets = [row(i) for i in (101, 111, 112, 113, 114)]
        found = intervals(provider, assets, state, NOW + timedelta(minutes=5))
        self.assertEqual(found["coin-101"]["market"]["observedAt"], cached_at)
        self.assertIsNone(found["coin-111"]["market"])
        self.assertNotIn("okxBulkPages", state["observations"])
        self.assertFalse(any(path == "/exchanges/okex/tickers" for _, path, _ in provider.calls))
        intervals(provider, assets, state, NOW + timedelta(minutes=30))
        self.assertEqual([params["page"] for _, path, params in provider.calls
                          if path == "/exchanges/okex/tickers"], [1])

    def test_page_experiment_environment_flag_requires_exact_opt_in(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(okx_page_experiment_enabled())
        with patch.dict("os.environ", {"SPOT_DISCOVERY_OKX_PAGE_EXPERIMENT": "true"}, clear=True):
            self.assertFalse(okx_page_experiment_enabled())
        with patch.dict("os.environ", {"SPOT_DISCOVERY_OKX_PAGE_EXPERIMENT": "1"}, clear=True):
            self.assertTrue(okx_page_experiment_enabled())

    def test_diagnostics_classify_http_quota_transport_and_warmup(self):
        class Fail(OKXProvider):
            def get(self, root, path, params=None):
                if root == CG:
                    error = RateLimited("limited")
                    error.code = 429
                    raise error
                if root == BINANCE:
                    raise URLError("secret must not leak")
                return super().get(root, path, params)
        state = {}
        intervals(Fail(), [row(1)], state, NOW)
        diag = state["observations"]["diagnostics"]
        self.assertEqual(diag["sources"]["binance"]["transport"], 1)
        self.assertEqual(diag["sources"]["coingecko"]["quota"], 1)
        self.assertEqual(diag["sources"]["coingecko"]["http"], {"429": 1})
        self.assertNotIn("secret", str(diag))
        provider, state = OKXProvider(), {}
        provider.okx_rows = []
        found = intervals(provider, [row(1)], state, NOW)
        self.assertEqual(found["coin-1"]["status"], "unavailable")
        self.assertEqual(state["observations"]["diagnostics"]["sources"]["okx"]["warmup"], 1)

    def test_application_quota_and_invalid_are_counted_without_messages(self):
        class Error(OKXProvider):
            def __init__(self, code):
                super().__init__()
                self.code = code

            def get(self, root, path, params=None):
                if root == OKX and path == "/public/instruments":
                    return {"code": self.code, "msg": "secret diagnostic"}
                return super().get(root, path, params)
        for code, bucket, quota in (("50011", "50011", 1), ("12345", "other", 0)):
            state = {}
            intervals(Error(code), [row(1)], state, NOW)
            diag = state["observations"]["diagnostics"]
            self.assertEqual(diag["sources"]["okx"]["application"], {bucket: 1})
            self.assertEqual(diag["sources"]["okx"]["quota"], quota)
            self.assertNotIn("secret", str(diag))

    def test_binance_candle_failure_falls_back_without_starving_okx(self):
        class Dual(DualProvider):
            def get(self, root, path, params=None):
                if root == BINANCE and path == "/klines":
                    self.calls.append((root, path, params))
                    raise HTTPError("https://example.invalid", 451, "blocked", {}, None)
                return super().get(root, path, params)
        provider, state = Dual(), {}
        found = intervals(provider, [row(i) for i in range(1, 5)], state, NOW)
        self.assertEqual(len(found), 4)
        self.assertTrue(all(value["market"]["exchange"] == "okx" and value["status"] == "available"
                            for value in found.values()))
        diag = state["observations"]["diagnostics"]
        self.assertEqual(diag["sources"]["binance"]["http"], {"451": 3})
        self.assertEqual(diag["sources"]["okx"]["observed"], 4)
        self.assertEqual(diag["top100"]["observed"], 4)

    def test_legacy_negative_mapping_is_refreshed_for_okx(self):
        provider = OKXProvider()
        for entry in ({"checkedAt": iso(NOW), "market": None},
                      {"checkedAt": iso(NOW), "market": None, "candidates": [], "venues": ["okx"]}):
            provider.calls.clear()
            state = {"observations": {"markets": {"coin-1": entry}}}
            found = intervals(provider, [row(1)], state, NOW)
            self.assertEqual(found["coin-1"]["market"]["exchange"], "okx")
            self.assertEqual(state["observations"]["markets"]["coin-1"]["mappingVersion"], 2)
            self.assertEqual(sum(root == CG for root, _, _ in provider.calls), 1)

    def test_old_okx_identity_is_not_trusted_when_refresh_is_rate_limited(self):
        class Limited(OKXProvider):
            def get(self, root, path, params=None):
                if root == CG:
                    raise RateLimited("limited")
                return super().get(root, path, params)
        old = {"exchange": "okx", "symbol": "S1-USDT", "base": "S1", "quote": "USDT",
               "identitySource": "coingecko-okx-ticker", "observedAt": iso(NOW)}
        state = {"observations": {"markets": {"coin-1": {
            "checkedAt": iso(NOW), "market": old, "candidates": [old], "venues": ["okx"]}}}}
        self.assertEqual(intervals(Limited(), [row(1)], state, NOW), {})
        self.assertEqual(state["observations"]["diagnostics"]["sources"]["coingecko"]["quota"], 1)
        found = intervals(OKXProvider(), [row(1)], state, NOW)
        self.assertEqual(found["coin-1"]["market"]["identitySource"], "coingecko-okex-ticker")

    def test_legacy_positive_binance_mapping_is_refreshed_for_okx(self):
        old = {"exchange": "binance", "symbol": "S1USDT", "base": "S1", "quote": "USDT",
               "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}
        state = {"observations": {"markets": {"coin-1": {"checkedAt": iso(NOW), "market": old}}}}
        provider = DualProvider()
        intervals(provider, [row(1)], state, NOW)
        entry = state["observations"]["markets"]["coin-1"]
        self.assertEqual([m["exchange"] for m in entry["candidates"]], ["binance", "okx"])
        self.assertEqual(entry["mappingVersion"], 2)
        self.assertEqual(sum(root == CG for root, _, _ in provider.calls), 1)

    def test_mapping_refreshed_during_scan_is_not_requested_twice(self):
        class AdvancingDateTime(datetime):
            ticks = 0

            @classmethod
            def now(cls, tz=None):
                cls.ticks += 1
                return NOW + timedelta(seconds=cls.ticks)

        provider = OKXProvider()
        with patch("spot_observations.datetime", AdvancingDateTime):
            intervals(provider, [row(1)], {})
        self.assertEqual(sum(root == CG for root, _, _ in provider.calls), 1)

    def test_fallback_uses_original_history_and_persists_only_winner(self):
        provider = DualProvider()
        end = int(NOW.timestamp() * 1000)
        provider.klines = [candle(end - STEP)]
        provider.okx_rows = []
        bars = [[end - i * STEP, 10, 11, 50] for i in (3, 2, 1)]
        state = {"observations": {"series": {"coin-1": {
            "symbol": "S1-USDT", "exchange": "okx", "quote": "USDT",
            "lastTopAt": iso(NOW), "bars": bars}}}}
        result = intervals(provider, [row(1)], state, NOW)["coin-1"]
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["market"]["exchange"], "okx")
        saved = state["observations"]["series"]["coin-1"]
        self.assertEqual(saved["exchange"], "okx")
        self.assertEqual(saved["bars"], bars)
        self.assertEqual(state["observations"]["barHistory"]["coin-1"]["exchange"], "okx")

    def test_fallback_preserves_best_partial_and_its_reason(self):
        end = int(NOW.timestamp() * 1000)
        for fail in (False, True):
            class Partial(DualProvider):
                def get(self, root, path, params=None):
                    if root == OKX and path == "/market/history-candles" and fail:
                        raise URLError("unavailable")
                    return super().get(root, path, params)
            provider, state = Partial(), {}
            provider.klines = [candle(end - STEP)]
            provider.okx_rows = []
            result = intervals(provider, [row(1)], state, NOW)["coin-1"]
            self.assertEqual((result["status"], result["reason"], result["market"]["exchange"]),
                             ("partial", "missing_or_stale_bars", "binance"))
            self.assertEqual(state["observations"]["series"]["coin-1"]["exchange"], "binance")

    def test_equal_partial_prefers_previous_venue_and_keeps_original_for_each_attempt(self):
        provider = DualProvider()
        end = int(NOW.timestamp() * 1000)
        provider.klines = [candle(end - STEP)]
        provider.okx_rows = []
        bars = [[end - STEP, 10, 11, 50]]
        old = {"symbol": "S1-USDT", "exchange": "okx", "quote": "USDT",
               "lastTopAt": iso(NOW), "bars": bars}
        state = {"observations": {"series": {"coin-1": old}}}
        with patch("spot_observations._series", wraps=_series) as collect_series:
            result = intervals(provider, [row(1)], state, NOW)["coin-1"]
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["market"]["exchange"], "okx")
        self.assertEqual(collect_series.call_count, 2)
        self.assertTrue(all(call.args[2] is old for call in collect_series.call_args_list))
        self.assertEqual(state["observations"]["series"]["coin-1"]["bars"], bars)

    def test_rotation_covers_1000_with_bounded_budget_and_real_quote(self):
        state = {}
        rows = [row(i) for i in range(1, 1001)]
        provider = Provider()
        for i in range(250):
            provider.calls.clear()
            provider.now = NOW + timedelta(minutes=5 * i)
            found = intervals(provider, rows, state, provider.now)
            self.assertLessEqual(sum(path.endswith("/tickers") for _, path, _ in provider.calls), 4)
        self.assertEqual(len(state["observations"]["markets"]), 1000)
        self.assertEqual(found["coin-1000"]["market"]["symbol"], "S1000USDT")
        self.assertEqual(found["coin-1000"]["quote"]["price"], 1000)
        self.assertIsNone(found["coin-1000"]["fiveMinute"])
        self.assertLessEqual(len(state["observations"]["series"]), 200)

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
        intervals(provider, [], state, NOW + timedelta(hours=25))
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
            "baseCoinId": f"coin-{i}", "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}}
            for i in range(1, 1001)}
        state = {"observations": {"markets": cache}}
        provider = Provider()
        found = intervals(provider, rows, state, NOW)
        report, _ = build(rows, cov, found, None, NOW)
        report["coverage"]["observationCollection"] = observation_summary(rows, found, state, NOW)
        bars = public_observations(report)
        self.assertLess(len(encoded(report)), MAX_REPORT_BYTES)
        self.assertLess(len(encoded(bars)), MAX_REPORT_BYTES)
        self.assertEqual(len(provider.calls), 104)
        self.assertEqual(len(bars["assets"]), 101)
        self.assertIn("coin-101", bars["assets"])
        self.assertEqual(report["assets"][100]["intervals"]["status"], "available")
        self.assertEqual(len(report["assets"][100]["intervals"]["fiveMinute"]["bars"]), 1)
        self.assertEqual(len(report["assets"][100]["intervals"]["fifteenMinute"]["bars"]), 3)
        self.assertEqual(report["assets"][100]["intervals"]["fiveMinute"]["closeQuote"],
                         found["coin-101"]["fiveMinute"]["closeQuote"])
        self.assertEqual(report["coverage"]["observationCollection"]["rank101To1000"]["attempted"], 1)
        self.assertEqual(report["coverage"]["observationCollection"]["rank101To1000"]["observed"], 1)
        self.assertEqual(report["coverage"]["observationCollection"]["rank101To1000"]["mode"],
                         "bounded_rotating_sample")
        bands = report["coverage"]["observationCollection"]["rank101To1000"]["byBand"]
        self.assertEqual((bands["top500"]["mapped"], bands["top500"]["eligible"],
                          bands["top500"]["attempted"], bands["top500"]["observed"]), (400, 400, 1, 1))
        self.assertEqual((bands["top1000"]["mapped"], bands["top1000"]["eligible"],
                          bands["top1000"]["attempted"], bands["top1000"]["observed"]), (500, 500, 0, 0))
        self.assertEqual(bands["top1000"]["reasons"], {"band_rotation": 500})
        self.assertEqual(report["coverage"]["observationCollection"]["barCoverageFile"],
                         "spot-discovery-bars.json")

    def test_signalled_pilot_and_50_events_roundtrip_full_publication(self):
        from test_discovery_events import scan, row as event_row

        rows, cov = collect(Pages(pages()), NOW)
        cache = {a["id"]: {"checkedAt": iso(NOW), "market": {
            "exchange": "binance", "symbol": f"S{a['market_cap_rank']}USDT",
            "base": f"S{a['market_cap_rank']}", "quote": "USDT",
            "baseCoinId": a["id"], "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}} for a in rows}
        state = {"observations": {"markets": cache},
                 "watchlist": {"coin-101": {"expiresAt": iso(NOW + timedelta(days=1))}}}
        found = intervals(Provider(), rows, state, NOW)
        report, _ = build(rows, cov, found, None, NOW)
        cov["capabilities"].update(continuousIntervals="partial", markets101To1000="partial")
        cov["observationCollection"] = observation_summary(rows, found, state, NOW)
        event_state = None
        for day in range(3):
            tick = NOW - timedelta(days=2 - day)
            inputs = [event_row("bitcoin", 1, tick)]
            inputs.extend(event_row(f"coin-{i+101}", i + (101 if day == 2 else 201), tick,
                                    price=11 if day == 2 else 10, volume=200 if day == 2 else 100,
                                    change=5 if day == 2 else 1) for i in range(50))
            event_report, event_state = scan(inputs, tick, event_state,
                                             observations=found if day == 2 else {})
        events = [e for e in event_report["signals"] if e["type"] == "breakout"]
        self.assertEqual(len(events), 50)
        report.update(signals=copy.deepcopy(events), signalCount=len(events),
                      publicationSlotMs=int(NOW.timestamp()*1000))
        for asset in report["assets"]:
            asset["metrics"]["relativeStrengthPct"] = 1.23
            asset.update(rankMovement=1, rankMovementReferenceAt=iso(NOW - timedelta(days=1)))
        original = {asset["id"]: copy.deepcopy(asset["intervals"]) for asset in report["assets"]}
        sidecar = public_observations(report)
        self.assertLess(len(encoded(report)), MAX_REPORT_BYTES)
        self.assertLess(len(encoded(sidecar)), MAX_REPORT_BYTES)
        self.assertEqual(report["signals"], events)
        self.assertEqual(cov["observationCollection"]["constituentBarsFile"], "spot-discovery-bars.json")
        for asset in report["assets"]:
            intervals_out = asset["intervals"]
            for period in ("fiveMinute", "fifteenMinute"):
                expected = original[asset["id"]].get(period)
                if expected:
                    restored = dict(intervals_out[period],
                                    bars=sidecar["assets"][asset["id"]]["constituentBars"][period])
                    self.assertEqual(restored, expected)

    def test_collision_and_rate_limit_never_infer_mapping(self):
        provider = Provider()
        market = {"exchange": "binance", "symbol": "S1USDT", "base": "S1", "quote": "USDT",
                  "identitySource": "coingecko-binance-ticker", "observedAt": iso(NOW)}
        state = {"observations": {"markets": {
            "coin-1": {"checkedAt": iso(NOW), "market": {**market, "baseCoinId": "coin-1"}},
            "coin-2": {"checkedAt": iso(NOW), "market": {**market, "baseCoinId": "coin-2"}}}}}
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
        slot = int(NOW.timestamp() * 1000)
        slot -= slot % 300_000
        with patch("publish_spot_discovery.snapshot", return_value=("old", None, None)), \
                patch("publish_spot_discovery.collect", return_value=([row(1)], coverage)), \
                patch("publish_spot_discovery.intervals", return_value={}) as interval_call, \
                patch("publish_spot_discovery.build", return_value=(report, state)), \
                patch("publish_spot_discovery.tree_entries", return_value={}), \
                patch("publish_spot_discovery.commit_files", return_value="commit") as commit:
            self.assertEqual(run("owner/repo", slot), "commit")
            self.assertEqual(interval_call.call_args.kwargs["slot_ms"], slot)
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

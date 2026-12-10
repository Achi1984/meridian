"""Replay the 50 consecutive published Dec 9 candidate sets from issue #2048."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research"))

from spot_discovery import iso
from spot_observations import STEP, intervals
from test_spot_observations import NOW, Provider, OKXProvider, row


def mapping(ident, symbol, at):
    return {"checkedAt": iso(at), "market": {
        "exchange": "binance", "symbol": symbol + "USDT", "base": symbol,
        "quote": "USDT", "baseCoinId": ident, "identitySource": "coingecko-binance-ticker",
        "observedAt": iso(at)}}


class PilotRankRotation(unittest.TestCase):
    def test_published_selection_replay(self):
        slots = json.loads((Path(__file__).parent / "fixtures/rank_band_slots.json").read_text())
        self.assertEqual(len(slots), 50)
        self.assertEqual([s["slot"] for s in slots],
                         list(range(slots[0]["slot"], slots[0]["slot"] + 50 * STEP, STEP)))
        all_ids = sorted({ident for s in slots for ident in s["upperIds"] + s["lowerIds"]})
        symbols = {ident: f"S{i}" for i, ident in enumerate(all_ids, 2)}
        provider, state = Provider(), {"observations": {}}
        # Only the universe, rank order within each band and recorded counts are
        # historical. The instrument mapping and provider below are test doubles;
        # empty candle responses deliberately generate zero simulated observations.
        provider.klines = []
        attempts = {"top500": 0, "top1000": 0}
        for i, sample in enumerate(slots):
            now = datetime.fromtimestamp(sample["slot"] / 1000, timezone.utc)
            provider.now = now
            upper, lower = sample["upperIds"], sample["lowerIds"]
            self.assertEqual((len(upper), len(lower)),
                             (sample["upperEligible"], sample["lowerEligible"]))
            self.assertEqual((sample["upperAttempts"], sample["lowerAttempts"],
                              sample["upperObserved"], sample["lowerObserved"]), (1, 0, 1, 0))
            # The prior globally ranked cursor from zero stays in the upper pool.
            self.assertIn((upper + lower)[i], upper)
            assets = [row(1)]
            for start, ids in ((101, upper), (501, lower)):
                assets.extend({"id": ident, "market_cap_rank": n} for n, ident in enumerate(ids, start))
            state["watchlist"] = {ident: {"expiresAt": iso(now)} for ident in upper + lower}
            state["observations"]["markets"] = {ident: mapping(ident, symbols[ident], now)
                                               for ident in upper + lower}
            state["observations"]["markets"]["coin-1"] = mapping("coin-1", "S1", now)
            provider.calls.clear()
            intervals(provider, assets, state, now, sample["slot"])
            bands = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]
            target = "top1000" if i % 2 else "top500"
            self.assertEqual([b for b in bands if bands[b]["selected"]], [target])
            self.assertEqual((bands[target]["attempted"], bands[target]["observed"]), (1, 0))
            attempts[target] += 1
            candles = [v["symbol"] for _, path, v in provider.calls if path == "/klines"]
            self.assertEqual(len(candles), 2)
            self.assertEqual(candles[0], "S1USDT")
            provider.calls.clear()
            intervals(provider, assets, state, now, sample["slot"])
            self.assertEqual([v["symbol"] for _, path, v in provider.calls if path == "/klines"],
                             ["S1USDT"])
        self.assertEqual(attempts, {"top500": 25, "top1000": 25})

    def test_one_okx_page_for_pilot_and_full_existing_top100_history(self):
        cache = {}
        for ident, base in (("coin-1", "S1"), ("coin-501", "S2")):
            cached = mapping(ident, base, NOW)
            cached.update(mappingVersion=2, venues=["okx"])
            cached["market"].update(exchange="okx", symbol=base+"-USDT",
                                    identitySource="coingecko-okex-ticker")
            cache[ident] = cached
        provider = OKXProvider()
        state = {"observations": {"markets": cache}}
        results = intervals(provider, [row(1), row(501)], state, NOW)
        requests = [params["instId"] for _, path, params in provider.calls
                    if path == "/market/history-candles"]
        self.assertEqual(requests, ["S1-USDT"] * 3 + ["S2-USDT"])
        self.assertEqual(results["coin-501"]["status"], "available")

    def test_deadline_before_transport_does_not_spend_slot(self):
        state = {"observations": {"markets": {"coin-501": mapping("coin-501", "S501", NOW)}}}
        provider = Provider()
        from spot_observations import _series

        def expire_before_fetch(*args, **kwargs):
            with patch("spot_observations.time.monotonic", return_value=float("inf")):
                return _series(*args, **kwargs)

        with patch("spot_observations._series", side_effect=expire_before_fetch):
            result = intervals(provider, [row(501)], state, NOW)
        diag = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]["top1000"]
        self.assertEqual((diag["selected"], diag["attempted"], diag["observed"]), (1, 0, 0))
        self.assertEqual(result["coin-501"]["reason"], "observation_deadline")
        self.assertNotIn("pilotAttemptSlotMs", state["observations"])
        intervals(provider, [row(501)], state, NOW)
        diag = state["observations"]["diagnostics"]["pilot101To1000"]["byBand"]["top1000"]
        self.assertEqual((diag["selected"], diag["attempted"], diag["observed"]), (1, 1, 1))

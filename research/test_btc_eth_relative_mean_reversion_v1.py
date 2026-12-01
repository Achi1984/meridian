import copy
import math
import unittest
from datetime import datetime, timezone

from btc_eth_relative_mean_reversion_v1 import (
    BAR_MS,
    BTC,
    CONTROL_SEED,
    ETH,
    _fill,
    replay,
)


def fixture(*, funding_complete=True, gap_at=None, start_at=None):
    start = start_at or int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    candles = {BTC: [], ETH: []}
    for index in range(260):
        at = start + index * BAR_MS
        if index == gap_at:
            continue
        ratio = (0.001 if index % 2 else -0.001)
        if index == 220:
            ratio = 0.01
        if index == 221:
            ratio = 0.001
        volume = 2500 if index in (214, 220) else 1000
        candles[BTC].append({
            "openTime": at, "open": 100.0,
            "close": 100.0 * math.exp(ratio),
            "quoteVolume": volume, "closed": True,
        })
        candles[ETH].append({
            "openTime": at, "open": 100.0,
            "close": 100.0, "quoteVolume": volume, "closed": True,
        })
    end = start + 260 * BAR_MS
    funding = {BTC: [], ETH: []}
    coverage = {
        asset: {
            "complete": funding_complete,
            "source": "official fixture",
            "start": start,
            "end": end,
        }
        for asset in (BTC, ETH)
    }
    return {
        "candles": candles,
        "funding": funding,
        "fundingCoverage": coverage,
    }


class BtcEthRelativeMeanReversionTests(unittest.TestCase):
    def test_decision_is_prior_only_and_fills_are_next_open_causal(self):
        data = fixture()
        result = replay(data, control_draws=1)

        trade = next(trade for trade in result["signalTrades"] if trade["exitAt"] is not None)
        times = [row["openTime"] for row in data["candles"][BTC]]
        signal_index = times.index(trade["signalAt"] - BAR_MS)
        entry_index = signal_index + 1
        self.assertEqual(trade["entryAt"], times[entry_index])
        self.assertEqual(trade["exitAt"], times[entry_index + 1])
        self.assertEqual(trade["exitReason"], "MEAN_REVERSION")
        self.assertEqual(trade["durationBars"], 1)
        self.assertGreater(trade["entryZ"], 2)

    def test_all_four_fills_charge_costs_and_stress_is_incremental(self):
        result = replay(fixture(), control_draws=1)
        trade = next(trade for trade in result["signalTrades"] if trade["exitAt"] is not None)

        self.assertEqual(trade["quoteFallbackFills"], 4)
        self.assertEqual(trade["quoteEvidence"], "proxy_or_missing")
        self.assertGreater(trade["spreadCostUSDT"], 0)
        self.assertGreater(trade["baseImpactCostUSDT"], 0)
        self.assertGreater(trade["feeCostUSDT"], 0)
        self.assertAlmostEqual(
            trade["netUSDT"],
            trade["referenceMoveUSDT"] - trade["spreadCostUSDT"]
            - trade["baseImpactCostUSDT"] - trade["feeCostUSDT"]
            + trade["fundingPnlUSDT"],
        )
        self.assertGreater(trade["stressIncrementalImpactUSDT"], 0)
        self.assertLess(trade["stressNetUSDT"], trade["netUSDT"])

    def test_proxy_spread_and_base_stress_impact_are_additive(self):
        fill = _fill(BTC, 0, 100.0, 1, {BTC: {}, ETH: {}})

        self.assertAlmostEqual(fill["raw"], 100.01, places=10)
        self.assertAlmostEqual(fill["base"], 100.02, places=10)
        self.assertAlmostEqual(fill["stress"], 100.22, places=10)
        self.assertAlmostEqual(fill["baseImpactCostPerUnit"], 0.01, places=10)
    def test_missing_official_funding_is_not_zero(self):
        result = replay(fixture(funding_complete=False), control_draws=1)
        trade = next(trade for trade in result["signalTrades"] if trade["exitAt"] is not None)

        self.assertIsNone(trade["fundingPnlUSDT"])
        self.assertIsNone(trade["netUSDT"])
        self.assertIsNone(trade["stressNetUSDT"])
        self.assertFalse(trade["costEvidenceComplete"])
        self.assertIn("OFFICIAL_FUNDING_COVERAGE_MISSING", trade["missingEvidence"])

    def test_positive_funding_credits_short_btc_at_settlement(self):
        data = fixture()
        result = replay(data, control_draws=1)
        trade = next(trade for trade in result["signalTrades"] if trade["exitAt"] is not None)
        data["funding"][BTC] = [{
            "time": trade["exitAt"], "rate": 0.001, "markPrice": 100.0,
        }]

        updated = replay(data, control_draws=1)
        funded = next(trade for trade in updated["signalTrades"] if trade["exitAt"] is not None)

        self.assertEqual(funded["btcPosition"], -1)
        self.assertGreater(funded["fundingPnlUSDT"], 0)

    def test_exact_time_quotes_are_used_and_not_counted_as_proxy(self):
        data = fixture()
        first = replay(data, control_draws=1)
        trade = next(trade for trade in first["signalTrades"] if trade["exitAt"] is not None)
        for asset in (BTC, ETH):
            data["quotes"] = data.get("quotes", {})
            data["quotes"][asset] = [
                {"time": trade["entryAt"], "bid": 99.99, "ask": 100.01},
                {"time": trade["exitAt"], "bid": 99.99, "ask": 100.01},
            ]

        result = replay(data, control_draws=1)
        quoted = next(trade for trade in result["signalTrades"] if trade["exitAt"] is not None)

        self.assertEqual(quoted["quoteEvidence"], "observed")
        self.assertEqual(quoted["quoteFallbackFills"], 0)
        self.assertTrue(result["quoteEvidence"]["actualQuoteDataSupplied"])

    def test_gap_resets_lookback_and_does_not_bridge_signal(self):
        result = replay(fixture(gap_at=190), control_draws=1)

        self.assertEqual(result["signalCounts"]["entries"], 0)

    def test_pilot_blocks_are_excluded_from_new_entries(self):
        start = int(datetime(2026, 9, 20, tzinfo=timezone.utc).timestamp() * 1000)
        result = replay(fixture(start_at=start), control_draws=1)

        self.assertEqual(result["signalCounts"]["entries"], 0)

    def test_both_quote_volumes_must_exceed_prior_medians(self):
        data = fixture()
        for asset in (BTC, ETH):
            data["candles"][asset][220]["quoteVolume"] = 1000
        result = replay(data, control_draws=1)

        self.assertEqual(result["signalCounts"]["entries"], 0)

    def test_zero_dispersion_is_skipped(self):
        data = fixture()
        for asset in (BTC, ETH):
            for row in data["candles"][asset]:
                row["close"] = 100.0
        result = replay(data, control_draws=1)

        self.assertEqual(result["signalCounts"]["entries"], 0)

    def test_unmatched_control_is_reported_without_relaxing_strata(self):
        data = fixture()
        for asset in (BTC, ETH):
            data["candles"][asset][214]["quoteVolume"] = 1000
        result = replay(data, control_draws=1)

        self.assertEqual(result["controlDraws"][0]["matched"], 0)
        self.assertEqual(
            result["controlDraws"][0]["unmatched"][0]["reason"],
            "NO_NONOVERLAPPING_ENTRY_IN_MATCH_STRATUM",
        )

    def test_seeded_controls_are_reproducible_and_match_duration(self):
        data = fixture()
        first = replay(data, seed=CONTROL_SEED, control_draws=2)
        second = replay(copy.deepcopy(data), seed=CONTROL_SEED, control_draws=2)

        self.assertEqual(first["controlDraws"], second["controlDraws"])
        signal = next(trade for trade in first["signalTrades"] if trade["exitAt"] is not None)
        control = first["controlDraws"][0]["trades"][0]
        self.assertEqual(control["durationBars"], signal["durationBars"])
        self.assertEqual(control["direction"], signal["direction"])

    def test_missing_bundle_fields_are_reported_not_silently_zeroed(self):
        result = replay({})

        self.assertEqual(result["status"], "INCONCLUSIVE_MISSING_INPUTS")
        self.assertEqual(len(result["missingInputs"]), 6)


if __name__ == "__main__":
    unittest.main()

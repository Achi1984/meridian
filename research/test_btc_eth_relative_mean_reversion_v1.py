import copy
import math
import unittest
from datetime import datetime, timezone

from btc_eth_relative_mean_reversion_v1 import (
    BAR_MS,
    BTC,
    CONTROL_SEED,
    ETH,
    FEE_BPS_PER_FILL,
    PROXY_HALF_SPREAD_BPS_PER_FILL,
    BASE_IMPACT_BPS_PER_FILL,
    STRESS_TOTAL_IMPACT_BPS_PER_FILL,
    NOTIONAL_USDT,
    _evaluate_trade,
    _control_draws,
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


def control_inputs(control_times, duration_bars):
    start = int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    rows = [
        {"time": start + i * BAR_MS, BTC: {"open": 100.0}, ETH: {"open": 100.0}}
        for i in range(32)
    ]
    signal_times = (start, start + BAR_MS)
    signals = []
    for i, (signal_at, duration) in enumerate(zip(signal_times, duration_bars)):
        stamp = datetime.fromtimestamp(signal_at / 1000, timezone.utc)
        signals.append({
            "id": f"signal-{i}",
            "entryAt": signal_at,
            "dateBlock": stamp.strftime("%Y-%m"),
            "utcHour": stamp.hour,
            "liquidityStratum": "LOW",
            "durationBars": duration,
            "directionSign": 1,
        })
    candidates = []
    for at in control_times:
        stamp = datetime.fromtimestamp(at / 1000, timezone.utc)
        candidates.append({
            "entryAt": at,
            "dateBlock": stamp.strftime("%Y-%m"),
            "utcHour": stamp.hour,
            "liquidityStratum": "LOW",
        })
    funding = {BTC: [], ETH: []}
    coverage = {
        asset: {"start": start, "end": rows[-1]["time"]}
        for asset in (BTC, ETH)
    }
    quotes = {BTC: {}, ETH: {}}
    return signals, candidates, rows, funding, coverage, quotes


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
        self.assertAlmostEqual(fill["stress"], 100.21, places=10)
        self.assertAlmostEqual(fill["baseImpactCostPerUnit"], 0.01, places=10)

    def test_stress_net_is_direct_four_fill_cashflow_for_both_directions(self):
        rows = [
            {"time": 0, BTC: {"open": 100.0}, ETH: {"open": 100.0}},
            {"time": BAR_MS, BTC: {"open": 100.0}, ETH: {"open": 100.0}},
        ]
        funding = {BTC: [], ETH: []}
        coverage = {
            asset: {"start": 0, "end": BAR_MS}
            for asset in (BTC, ETH)
        }

        for quote_mode in ("observed_flat", "observed_spread", "proxy"):
            observed = quote_mode != "proxy"
            quotes = {BTC: {}, ETH: {}}
            if quote_mode == "observed_flat":
                quotes = {
                    asset: {0: (100.0, 100.0), BAR_MS: (100.0, 100.0)}
                    for asset in (BTC, ETH)
                }
            elif quote_mode == "observed_spread":
                quotes = {
                    asset: {0: (99.99, 100.01), BAR_MS: (99.99, 100.01)}
                    for asset in (BTC, ETH)
                }
            for direction in (-1, 1):
                with self.subTest(quote_mode=quote_mode, direction=direction):
                    trade = _evaluate_trade(
                        "stress-cashflow", 0, 1, direction, rows,
                        funding, coverage, quotes, "TEST",
                    )
                    expected_base = expected_stress = expected_stress_impact = expected_stress_fees = 0.0
                    positions = {BTC: -direction, ETH: direction}
                    for asset, position in positions.items():
                        entry_side, exit_side = position, -position
                        mid = 100.0

                        def fill_price(side, level):
                            if observed:
                                bid, ask = (100.0, 100.0) if quote_mode == "observed_flat" else (99.99, 100.01)
                                raw = ask if side > 0 else bid
                            else:
                                raw = mid * (
                                    1.0 + side * PROXY_HALF_SPREAD_BPS_PER_FILL / 10_000.0
                                )
                            if level == "base":
                                return raw + side * mid * BASE_IMPACT_BPS_PER_FILL / 10_000.0
                            if level == "stress":
                                return raw + side * mid * STRESS_TOTAL_IMPACT_BPS_PER_FILL / 10_000.0
                            return raw

                        entry_base = fill_price(entry_side, "base")
                        quantity = NOTIONAL_USDT / entry_base
                        exit_base = fill_price(exit_side, "base")
                        entry_stress = fill_price(entry_side, "stress")
                        exit_stress = fill_price(exit_side, "stress")
                        expected_base += quantity * position * (exit_base - entry_base)
                        expected_base -= quantity * (entry_base + exit_base) * FEE_BPS_PER_FILL / 10_000.0
                        expected_stress += quantity * position * (exit_stress - entry_stress)
                        expected_stress -= (
                            quantity * (entry_stress + exit_stress) * FEE_BPS_PER_FILL / 10_000.0
                        )
                        expected_stress_fees += (
                            quantity * (entry_stress + exit_stress) * FEE_BPS_PER_FILL / 10_000.0
                        )
                        expected_stress_impact += quantity * (
                            abs(entry_stress - fill_price(entry_side, "raw"))
                            + abs(exit_stress - fill_price(exit_side, "raw"))
                        )

                    self.assertAlmostEqual(trade["baseFillCashflowUSDT"], expected_base, places=10)
                    self.assertAlmostEqual(trade["stressFillCashflowUSDT"], expected_stress, places=10)
                    self.assertAlmostEqual(trade["netUSDT"], expected_base, places=10)
                    self.assertAlmostEqual(trade["stressNetUSDT"], expected_stress, places=10)
                    self.assertAlmostEqual(
                        trade["stressImpactCostUSDT"], expected_stress_impact, places=10
                    )
                    self.assertAlmostEqual(trade["stressFeeCostUSDT"], expected_stress_fees, places=10)
                    if quote_mode == "observed_flat":
                        self.assertAlmostEqual(trade["netUSDT"], -0.2400000024, places=10)
                        self.assertAlmostEqual(trade["stressNetUSDT"], -1.00000001, places=10)
                        self.assertAlmostEqual(
                            trade["stressImpactCostUSDT"], 0.800000008, places=10
                        )
                    else:
                        self.assertAlmostEqual(trade["netUSDT"], -0.2800000112, places=10)
                        self.assertAlmostEqual(trade["stressNetUSDT"], -1.0400000416, places=10)
                        self.assertAlmostEqual(
                            trade["stressImpactCostUSDT"], 0.800000032, places=10
                        )
                    if quote_mode == "observed_spread":
                        self.assertGreater(trade["spreadCostUSDT"], 0)
                    self.assertAlmostEqual(
                        trade["stressNetUSDT"],
                        trade["stressFillCashflowUSDT"] + trade["fundingPnlUSDT"],
                        places=10,
                    )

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

    def test_reverse_ordered_disjoint_control_intervals_both_match(self):
        at = lambda day, hour: int(
            datetime(2020, 1, day, hour, tzinfo=timezone.utc).timestamp() * 1000
        )
        inputs = control_inputs(
            [at(3, 0), at(2, 4)],
            [1, 1],
        )

        draw = _control_draws(*inputs[:6], seed=1, draw_count=1)[0]

        self.assertEqual(draw["matched"], 2)
        self.assertEqual(draw["unmatched"], [])
        self.assertEqual(
            {trade["entryAt"] for trade in draw["trades"]},
            {at(3, 0), at(2, 4)},
        )

    def test_overlapping_control_intervals_reject_second_entry(self):
        at = lambda day, hour: int(
            datetime(2020, 1, day, hour, tzinfo=timezone.utc).timestamp() * 1000
        )
        inputs = control_inputs(
            [at(2, 0), at(2, 4)],
            [2, 2],
        )

        draw = _control_draws(*inputs[:6], seed=1, draw_count=1)[0]

        self.assertEqual(draw["matched"], 1)
        self.assertEqual(len(draw["unmatched"]), 1)
        self.assertEqual(
            draw["unmatched"][0]["reason"],
            "NO_NONOVERLAPPING_ENTRY_IN_MATCH_STRATUM",
        )

    def test_adjacent_control_intervals_are_eligible_and_reproducible(self):
        at = lambda day, hour: int(
            datetime(2020, 1, day, hour, tzinfo=timezone.utc).timestamp() * 1000
        )
        inputs = control_inputs(
            [at(2, 0), at(2, 4)],
            [1, 1],
        )

        first = _control_draws(*inputs[:6], seed=1, draw_count=1)[0]
        second = _control_draws(*inputs[:6], seed=1, draw_count=1)[0]

        self.assertEqual(first["matched"], 2)
        self.assertEqual(first["unmatched"], [])
        self.assertEqual(first, second)

    def test_control_duration_follows_its_matched_direction(self):
        day = 6 * BAR_MS
        start = int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        inputs = control_inputs([start + 2 * day, start + 3 * day], [1, 3])
        signals = inputs[0]
        signals[1].update(entryAt=start + day, utcHour=0, directionSign=-1)

        draw = _control_draws(*inputs, seed=1, draw_count=1)[0]
        actual = {
            trade["matchedSignalId"]: (trade["direction"], trade["durationBars"])
            for trade in draw["trades"]
        }
        self.assertEqual(actual, {
            "signal-0": ("SHORT_BTC_LONG_ETH", 1),
            "signal-1": ("LONG_BTC_SHORT_ETH", 3),
        })

    def test_unmatched_loss_is_excluded_from_paired_drawdowns(self):
        data = fixture()
        for asset in (BTC, ETH):
            data["candles"][asset][226]["quoteVolume"] = 2500
        data["candles"][BTC][226]["close"] = 100 * math.exp(-0.02)
        data["candles"][BTC][227]["close"] = 100

        result = replay(data, control_draws=1)
        self.assertEqual(result["signalCounts"]["completed"], 2)
        self.assertEqual(result["controlDraws"][0]["matched"], 1)
        paired = result["signalMinusControl"]
        for field in ("maxDrawdownDeltaUSDTByDraw", "stressMaxDrawdownDeltaUSDTByDraw"):
            with self.subTest(field=field):
                self.assertEqual(len(paired[field]), 1)
                self.assertAlmostEqual(paired[field][0], 0, places=10)

    def test_gate_requires_100_mutually_funded_pairs_in_every_draw(self):
        start = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        data = fixture(start_at=start)
        first_signal = 220
        # A shock every third day yields 101 signals; each has daily control candidates.
        length = first_signal + 101 * 18
        for asset in (BTC, ETH):
            candles = []
            for index in range(length):
                offset = index - first_signal
                ratio = 0.001 if index % 2 else -0.001
                if offset >= 0 and offset % 18 == 0:
                    ratio = 0.01
                candles.append({
                    "openTime": start + index * BAR_MS, "open": 100.0,
                    "close": 100 * math.exp(ratio) if asset == BTC else 100.0,
                    "quoteVolume": 2500 if offset >= -6 and offset % 6 == 0 else 1000,
                    "closed": True,
                })
            data["candles"][asset] = candles
            # The first signal and the preceding day's candidate precede funding coverage.
            data["fundingCoverage"][asset].update(
                start=start + (first_signal + 2) * BAR_MS, end=start + length * BAR_MS
            )

        result = replay(data, seed=6, control_draws=1)
        draw = result["controlDraws"][0]
        self.assertEqual(result["signalCounts"]["completedWithCostEvidence"], 100)
        self.assertEqual(draw["base"]["count"], 100)
        self.assertTrue(result["gate"]["multipleTimeBlocks"])
        self.assertFalse(result["gate"]["pass"])
        self.assertEqual(draw["completePairedCount"], 99)

    def test_missing_bundle_fields_are_reported_not_silently_zeroed(self):
        result = replay({})

        self.assertEqual(result["status"], "INCONCLUSIVE_MISSING_INPUTS")
        self.assertEqual(len(result["missingInputs"]), 6)


if __name__ == "__main__":
    unittest.main()

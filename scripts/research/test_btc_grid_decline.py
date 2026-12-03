import unittest

import btc_grid_decline as study
import btc_grid_paper as grid


def rows_for(closes, start=study.DISCOVERY):
    return [{"timestamp": start + (i - study.LOOKBACK) * grid.BAR, "open": p,
             "high": p * 1.02, "low": p * .98, "close": p, "closed": True}
            for i, p in enumerate(closes)]


class DeclineTest(unittest.TestCase):
    def test_strict_gate_and_explicit_recovery(self):
        self.assertFalse(study.buy_gate([100] * 16, False))
        self.assertTrue(study.buy_gate(list(range(120, 104, -1)), False))
        self.assertFalse(study.buy_gate(list(range(100, 116)), False))
        self.assertTrue(study.buy_gate([105] * 13 + [100, 101, 102], True))
        self.assertTrue(study.buy_gate([100] * 13 + [102, 102, 103], True))
        self.assertFalse(study.buy_gate([100] * 13 + [101, 102, 103], True))

    def test_same_orders_before_pause_and_sales_during_pause(self):
        rows = rows_for([120 - i for i in range(16)] + [105, 106, 107, 108])
        first = study.cohort(rows, study.DISCOVERY + grid.BAR, study.DISCOVERY, study.FORWARD)
        baseline, pause = first["arms"]["fixed"], first["arms"]["buyPause"]
        self.assertEqual((baseline["buyFills"], pause["buyFills"]), (1, 0))
        self.assertEqual((baseline["sellFills"], pause["sellFills"]), (1, 1))
        self.assertEqual(first["barsByPhase"]["paused"], 1)
        self.assertEqual(first, study.cohort(rows[:-3], study.DISCOVERY + grid.BAR,
                                            study.DISCOVERY, study.FORWARD))

    def test_phase_attribution_and_reference_account_match_existing_grid(self):
        warmup = [110 - i / 2 for i in range(16)]
        closes = [100 - i / 3 for i in range(20)] + [94 + i for i in range(25)]
        rows = rows_for(warmup + closes)
        result = study.cohort(rows, study.DISCOVERY + len(closes) * grid.BAR,
                              study.DISCOVERY, study.FORWARD)
        self.assertEqual(sum(result["barsByPhase"].values()), len(closes))
        self.assertEqual(result["resumeEvents"], 1)
        self.assertEqual(result["barsByPhase"]["recovery"], 16)
        self.assertAlmostEqual(sum(result["markExcessChangeByPhaseUSDT"].values()),
                               result["markExcessVsFixedUSDT"])
        bars = [tuple(r[k] for k in ("open", "high", "low", "close")) for r in rows]
        legacy = grid.simulate([bars[0]] * (672 - 16) + bars, include_accounts=True)
        for key in ("btc", "fees", "cash", "fills", "cycles"):
            self.assertEqual(legacy["accountStates"]["fixed"][key], result["arms"]["fixed"][key])

    def test_scheduled_fresh_holdout_identity_gaps_and_endpoint(self):
        rows = rows_for([100] * (16 + 7 * 96 + 1), study.FORWARD)
        self.assertEqual(study.report(rows, study.FORWARD - 1)["forward"]["status"], "scheduled")
        self.assertEqual(study.report(rows, study.FORWARD)["forward"]["status"], "waiting")
        final = study.report(rows, study.FORWARD + 8 * study.DAY)["forward"]
        self.assertEqual((final["status"], final["barsCovered"]), ("final", 672))
        self.assertEqual(final["arms"]["fixed"], final["arms"]["buyPause"])
        del rows[20]
        self.assertEqual(study.report(rows, study.FORWARD + study.DAY)["forward"]["status"], "unavailable")

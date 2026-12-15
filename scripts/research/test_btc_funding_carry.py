import unittest
from btc_funding_carry import CAPITAL, HOUR, PERIOD, START, OKX_BTC_STEP, check_okx_sizes, entry_size, forward, funding_diagnostics, replay


def instruments(kind):
    if kind == "SPOT":
        return [dict(instId="BTC-USDT", state="live", baseCcy="BTC", quoteCcy="USDT",
                     lotSz="0.00000001", minSz="0.00001")]
    return [dict(instId="BTC-USDT-SWAP", state="live", ctType="linear", settleCcy="USDT",
                 ctValCcy="BTC", ctVal="0.01", ctMult="1", lotSz="0.01", minSz="0.01")]


class CarryTest(unittest.TestCase):
    def test_entry_does_not_collect_past_funding(self):
        rows = [(START, .001, 100, 100, 100), (START+PERIOD, .001, 150, 150, 150)]
        result = replay(rows, START, warmup=[.001]*20)
        self.assertEqual(result["settlementsHeld"], 1)
        self.assertEqual(result["basis"], 0)
        self.assertAlmostEqual(result["funding"], .6)
        self.assertAlmostEqual(result["equity"], CAPITAL+.6-.84-1.26)

    def test_archive_preserves_hedge_until_normal_exit_and_blocks_reentry(self):
        rates = [.001, .001, -.1] + [.01] * 25
        rows = [(START+i*PERIOD, rate, 100+i, 100+i, 100+i) for i,rate in enumerate(rates)]
        archived = replay(rows, START, warmup=[.001]*20, archive_at=START)
        baseline = replay(rows, START, warmup=[.001]*20)
        self.assertEqual((archived["entries"], archived["settlementsHeld"], archived["exits"]), (1, 2, 1))
        self.assertEqual(archived["quantity"], 0)
        self.assertEqual(baseline["entries"], 2)
        always = replay(rows, START, mode="always", warmup=[.001]*20, archive_at=START)
        self.assertGreater(always["quantity"], 0)
        self.assertEqual(always["settlementsHeld"], len(rows)-1)

    def test_paired_lot_and_budget(self):
        self.assertEqual(entry_size(1000, 58739.4, OKX_BTC_STEP), .0068)
        self.assertEqual(entry_size(1000, 62500, OKX_BTC_STEP), .0064)
        rows = [(START, .001, 5_000_000, 5_000_000, 5_000_000)]
        result = replay(rows, START, warmup=[.001]*20, step=OKX_BTC_STEP)
        self.assertEqual((result["entries"], result["costs"], result["quantity"]), (0, 0, 0))

    def test_changed_contract_pauses_replay(self):
        def changed(path, instType, **kwargs):
            rows = instruments(instType)
            if instType == "SWAP":
                rows[0]["ctVal"] = "0.1"
            return rows
        with self.assertRaisesRegex(ValueError, "ctVal"):
            check_okx_sizes(changed)

    def test_gap_rejected(self):
        with self.assertRaises(ValueError):
            replay([(START,0,100,100,100),(START+2*PERIOD,0,100,100,100)],
                   START, warmup=[0]*20)

    def test_diagnostics_use_exact_settlements_and_exclude_future_rates(self):
        rates = {START + i*PERIOD: 0. for i in range(-21, 2)}
        rates[START - 21*PERIOD] = rates[START + PERIOD] = 9.
        rates[START - 2*PERIOD], rates[START - PERIOD], rates[START] = -.001, .001, .003
        stats = funding_diagnostics(rates, START)
        self.assertEqual((stats["firstSettlement"], stats["lastSettlement"], stats["count"]),
                         (START - 20*PERIOD, START, 21))
        self.assertEqual((stats["medianRate"], stats["positiveCount"]), (0., 2))
        self.assertAlmostEqual(stats["positiveShare"], 2/21)
        self.assertAlmostEqual(stats["largestPositiveShareOfPositiveRates"], .75)
        self.assertAlmostEqual(stats["meanRate"], .003/21)
        self.assertAlmostEqual(stats["meanRateExcludingHighest"], 0.)

    def test_nonpositive_or_missing_rates(self):
        rates = {START - i*PERIOD: -.0001 for i in range(21)}
        stats = funding_diagnostics(rates, START)
        self.assertEqual(stats["positiveShare"], 0)
        self.assertIsNone(stats["largestPositiveShareOfPositiveRates"])
        for bad in (None, float("nan")):
            rates[START - PERIOD] = bad
            with self.assertRaises(ValueError):
                funding_diagnostics(rates, START)

    def test_schedule_and_future_prices(self):
        def read(path, after=None, **kwargs):
            if path == "public/instruments":
                return instruments(kwargs["instType"])
            if path.startswith("public/"):
                latest = (after-1)//PERIOD*PERIOD
                return [dict(fundingTime=latest-i*PERIOD, realizedRate="0.00001") for i in range(100)]
            latest = (after-1)//HOUR*HOUR
            return [[latest-i*HOUR, "100", "1"] for i in range(100)]
        planned = forward(START+HOUR, read)
        self.assertEqual(planned["phase"], "planned")
        self.assertIsNone(planned["fundingDiagnostics"])
        first = forward(START+2*HOUR, read)
        self.assertEqual(first["fundingDiagnostics"]["meanRate"], first["accounts"]["filtered"]["meanRate"])
        self.assertEqual(first["accounts"]["filtered"]["quantity"], 0)
        self.assertEqual(first["accounts"]["always"]["funding"], 0)
        self.assertGreater(first["accounts"]["always"]["quantity"], 0)


if __name__ == "__main__":
    unittest.main()

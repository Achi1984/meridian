import copy
import unittest

from daytrader_funding import HOUR, SYMBOL, pnl, reconcile


def fill(at, fraction):
    return dict(at=at, fraction=fraction, pnlBeforeFundingUSDT=1.)


def leg(side="long"):
    return dict(at=HOUR, side=side, quantity=2, net=3.,
                fills=[fill(7*HOUR, 0.4), fill(9*HOUR, 0.6)])


def receipt(t):
    return dict(instId=SYMBOL, fundingTime=str(t), realizedRate="0.001")


def evidence():
    return dict(instrument=SYMBOL, history=[receipt(i*HOUR) for i in (16,8,0)],
                markCandles={str(8*HOUR): [[str(8*HOUR),"100","102","99","101","1"]]})


MARKS = [dict(instId=SYMBOL, ts=str(8*HOUR), markPx="100")]


class FundingTests(unittest.TestCase):
    def test_partial_and_sign(self):
        for side, expected in (("long", -0.12), ("short", 0.12)):
            result = pnl(leg(side), evidence(), MARKS)
            self.assertEqual(result["status"], "verified_nonzero")
            self.assertAlmostEqual(result["fundingUSDT"], expected)
            self.assertAlmostEqual(result["netAfterFundingUSDT"], 3+expected)

    def test_exposed_without_exact_mark_and_no_exposure(self):
        trade = leg()
        result = pnl(trade, evidence(), [])
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["netAfterFundingUSDT"])
        self.assertLess(result["fundingRangeUSDT"][0], -0.12)
        trade["fills"][-1]["at"] = 7*HOUR
        self.assertEqual(pnl(trade, evidence(), [])["status"], "verified_zero")

    def test_missing_history_same_ms_and_wrong_instrument(self):
        data = evidence()
        data["history"].pop(1)
        self.assertEqual(pnl(leg(), data, MARKS)["status"], "unknown")
        trade = leg()
        trade["fills"][0]["at"] = 8*HOUR
        self.assertEqual(pnl(trade, evidence(), MARKS)["status"], "unknown")
        data = evidence()
        data["history"][1]["instId"] = "BTC-USDC-SWAP"
        self.assertEqual(pnl(leg(), data, MARKS)["status"], "unknown")

    def test_paired_exposure_and_idempotency(self):
        base = fill(7*HOUR, 0.4)
        cohort = dict(id=f"{SYMBOL}:0:{HOUR}", side="long", quantity=2, baselineFills=[base],
                      coverage=dict(missed=2), primaryFills=[fill(9*HOUR, 0.6)], shadowFills=[fill(7*HOUR+100, 0.6)],
                      comparison=dict(status="matched", primaryNetBeforeFundingUSDT=2.,
                                      shadowNetBeforeFundingUSDT=2.))
        bot = dict(trades=[], tp1ShadowStudy=dict(cohorts=[cohort, dict(id="open")]))
        original = copy.deepcopy(bot)
        result = reconcile(bot, evidence(), MARKS)
        self.assertEqual(result, reconcile(bot, evidence(), MARKS))
        self.assertEqual(original, bot)
        self.assertEqual((result["registeredPairs"], result["fundingVerifiedPairs"]), (2,1))
        self.assertEqual(result["fullyObservedVerifiedPairs"], 0)
        self.assertAlmostEqual(result["pairedPositions"][0]["deltaAfterFundingUSDT"], 0.12)

    def test_missing_fills_do_not_create_portfolio_net(self):
        trade = dict(observedAt=HOUR, signalClose=0, **leg())
        result = reconcile(dict(trades=[trade], closedCount=2), evidence(), MARKS)
        self.assertIsNone(result["primaryNetAfterFundingRangeUSDT"])


if __name__ == "__main__":
    unittest.main()

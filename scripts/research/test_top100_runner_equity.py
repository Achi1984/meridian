import unittest

from top100_runner_equity import valuation


class EquityTest(unittest.TestCase):
    def setUp(self):
        self.pos = dict(costUSDT="100", entryQuote=dict(bookTimeMs=1000, netSaleQuote="99.60"))
        self.state = dict(asOf=1100, cashUSDT="901", closed=[dict(netPnlUSDT="1")],
                          positions={"ABC-USDT": self.pos})

    def test_entry_mark_and_exit_net(self):
        self.assertEqual(valuation(self.state)["liquidationEquityUSDT"], "1000.6")
        self.pos["lastExitQuote"] = dict(at=1010, netUSDT="98.7")
        result = valuation(self.state)
        self.assertEqual((result["realizedUSDT"], result["unrealizedUSDT"],
                          result["liquidationEquityUSDT"]), ("1", "-1.3", "999.7"))

    def test_failed_or_stale_quote_leaves_total_unknown(self):
        self.pos["lastExitAttempt"] = dict(at=1050)
        self.assertIsNone(valuation(self.state)["liquidationEquityUSDT"])
        self.pos["lastExitQuote"] = dict(at=1060, netUSDT="99")
        self.assertTrue(valuation(self.state)["complete"])
        self.state["asOf"] += 61000
        self.assertIsNone(valuation(self.state)["unrealizedUSDT"])
        self.state["positions"].clear()
        self.assertEqual(valuation(self.state)["liquidationEquityUSDT"], "901")

    def test_partial_depth_or_missing_exit_timestamp(self):
        self.pos.update(sellBase="2", lastExitQuote=dict(at=1050, netUSDT="90", fullSizeBase="1"))
        self.assertIsNone(valuation(self.state)["liquidationEquityUSDT"])
        self.pos["lastExitQuote"] = dict(netUSDT="90")
        self.assertIsNone(valuation(self.state)["liquidationEquityUSDT"])

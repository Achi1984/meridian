import unittest

if __package__:
    from .btc_size_paper import replay
else:
    from btc_size_paper import replay


def ledger():
    # Short loses, loses, wins, wins. Final transaction resumes full size.
    trades = []
    equity = 1000.0
    for i, movement in enumerate((1, 1, -1, -1)):
        start = i * 10
        fixed = -10 * movement
        net = fixed * equity / 1000
        trades.append({
            "entryBar": start, "exitBar": start + 5, "exitObservedAt": start + 6,
            "entry": 100, "exit": 100 + movement, "unverifiedFundingHours": [],
            "net": {"fixed": fixed, "compound": net},
            "fees": {"fixed": 0, "compound": 0},
            "funding": {"fixed": 0, "compound": 0},
        })
        equity += net
    return {"trades": trades, "compound": {"closed": 4, "balance": equity},
            "position": None}


class SizingTest(unittest.TestCase):
    def test_halves_only_after_observed_adverse_move(self):
        result = replay(ledger(), "Short")
        self.assertEqual([x["riskFraction"] for x in result["trades"]], [1, .5, .5, 1])
        self.assertAlmostEqual(result["modeledCloseDrawdownPct"], 1.495)
        self.assertAlmostEqual(result["modeledNetUSDT"], 990 * .995 * 1.005 * 1.01 - 1000)

    def test_sign_and_funding_are_separate(self):
        bot = ledger()
        bot["trades"][0]["unverifiedFundingHours"] = [2]
        result = replay(bot, "Long")
        self.assertEqual([x["riskFraction"] for x in result["trades"]], [1, 1, 1, .5])
        self.assertEqual(result["fundingStatus"], "provisional")
        self.assertEqual(result["unverifiedFunding"][0]["hours"], [2])

    def test_late_exit_rejected(self):
        bot = ledger()
        bot["trades"][0]["exitObservedAt"] = 10
        with self.assertRaises(ValueError):
            replay(bot, "Short")

    def test_pending_funding_never_assumed_zero(self):
        bot = ledger()
        bot["trades"][0]["funding"]["fixed"] = None
        with self.assertRaises(ValueError):
            replay(bot, "Short")

    def test_unreconciled_balance_rejected(self):
        bot = ledger()
        bot["compound"]["balance"] += 5
        with self.assertRaises(ValueError):
            replay(bot, "Short")

    def test_excludes_open_position(self):
        bot = ledger()
        bot["position"] = {"unrealized": -300}
        bot["compound"]["balance"] = 700
        self.assertTrue(replay(bot, "Short")["openExcluded"])


if __name__ == "__main__":
    unittest.main()

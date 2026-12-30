import unittest
from retire import eligible


class StopTests(unittest.TestCase):
    def test_require_both_accounts_and_complete_loss_evidence(self):
        bad = dict(closed=30, realizedUSDT=-1, profitFactor=.99)
        self.assertTrue(eligible(dict(baseline=bad, excludeUsdStablecoins=bad)))
        self.assertFalse(eligible(dict(baseline=bad)))
        for updates in [dict(closed=29),dict(realizedUSDT=0,profitFactor=1),dict(realizedUSDT=1,profitFactor=None)]:
            self.assertFalse(eligible(dict(baseline=bad, excludeUsdStablecoins=bad | updates)))

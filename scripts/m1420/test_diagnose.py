import unittest
from diagnose import flags,profile


class WarningTest(unittest.TestCase):
    def test_vote(self):
        self.assertTrue(flags('50','51',.0001,0))
        self.assertTrue(flags('50','51',-.001,.56))
        self.assertFalse(flags('50','51',0,.55))
        self.assertFalse(flags('50','50',.001,.55))

    def test_missing(self):
        self.assertIsNone(flags('0','1',.01,.6))
        self.assertIsNone(flags('10','',.01,.6))
        self.assertIsNone(flags('10','11',None,.6))

    def test_bad_share(self):
        with self.assertRaises(ValueError):
            flags('1','2',0,1.1)

    def test_no_trades(self):
        self.assertEqual(profile([])['net'],0)
        self.assertIsNone(profile([])['btc'])

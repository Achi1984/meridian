import unittest
from first121 import classify,returns,Q,summarize


class First121(unittest.TestCase):
    def test_terminal_crossing_does_not_count(self):
        self.assertIsNone(classify([(Q,.009),(2*Q,.021)])['activation'])

    def test_recovery(self):
        z=classify([(Q,.01),(2*Q,.005),(3*Q,.012)])
        self.assertEqual((z['activation'],z['pullback']),(Q,2*Q))
        self.assertTrue(z['recovered'] and z['continuation'])

    def test_equal(self):
        z=classify([(Q,.02),(2*Q,.011),(3*Q,.02)])
        self.assertFalse(z['continuation'])
        self.assertIsNone(z['pullback'])

    def test_terminal_pullback(self):
        z=classify([(Q,.02),(2*Q,-.001)])
        self.assertEqual(z['pullback'],2*Q)
        self.assertFalse(z['recovered'])

    def test_missing_or_unordered(self):
        with self.assertRaises(ValueError):
            classify([(Q,.02),(Q,.021)])
        with self.assertRaises(ValueError):
            list(returns({0:1,2*Q:1},{},0,2*Q,7))

    def test_fees_and_funding(self):
        values=list(returns({0:100,Q:110,2*Q:100},{0:1,Q:.001},0,2*Q,14))
        self.assertAlmostEqual(values[0][1],.1-.00294-.0011)
        self.assertAlmostEqual(values[-1][1],-.0028-.0011)

    def test_non_active(self):
        r=dict(entry=1643414400000,bp=7,era='early',**classify([(Q,-.01)]))
        self.assertTrue(all(x['continuation_pct'] is None for x in summarize([r])))

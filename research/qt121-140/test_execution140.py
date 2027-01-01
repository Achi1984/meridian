import unittest
from execution140 import algo,mt,read,stress


class ExecutionTests(unittest.TestCase):
    def inputs(self):
        return [read('algo140.json'),read('../qt81-100/snapshots.json')['v12-algo-120'],
                read('legs140.csv'),read('../qt41-60/proxies.csv')]

    def test_decomposition(self):
        a=algo(*self.inputs())
        self.assertAlmostEqual(a['paper_usdt']+a['entry_first_delta']+a['exit_second_delta'],a['minute7'])
        self.assertAlmostEqual(a['paper_usdt'],68.4185,4)
        self.assertLess(a['minute7_minus_model_without_largest_improvement'],0)
        self.assertIsNone(a['verified_net'])

    def test_duplicate(self):
        args=self.inputs()
        args[2][1]=args[2][0]
        with self.assertRaises(ValueError):
            algo(*args)

    def test_changed_evidence(self):
        args=self.inputs()
        args[2][0]['exchange_fill']='0.1'
        with self.assertRaises(ValueError):
            algo(*args)

    def test_adverse(self):
        self.assertAlmostEqual(stress(-4,.2,[100,-100],2),-4.24)
        self.assertIsNone(stress(5,1,[None],1))
        with self.assertRaises(ValueError):
            stress(0,0,[float('nan')],1)

    def test_unknown(self):
        x=mt(read('mt140.json'))
        self.assertEqual(x['financing'],[0,135])
        self.assertIsNone(x['historical_financing'])
        self.assertIsNone(x['verified_net'])
        self.assertAlmostEqual(x['single_event_delta_usd_by_bp']['1'],-.03096)

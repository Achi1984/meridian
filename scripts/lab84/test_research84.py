import unittest
from unittest.mock import patch

from research84 import SPLIT, calibrate, common, paired, path, triggers


class Paired(unittest.TestCase):
    def setUp(self):
        self.b = [dict(open=100.,close=100.,time=k*900000) for k in range(90)]

    def test_shared_lockout_and_boundary(self):
        with patch('research84.signal',return_value=True):
            self.assertEqual(list(common(self.b,5,69)),[5])
            self.assertEqual(list(common(self.b,5,70)),[5,37])

    def test_calibration_excludes_late_data(self):
        with self.assertRaises(ValueError):
            calibrate(self.b,{},[SPLIT-16],16)
        self.assertEqual(calibrate(self.b,{},[1],16),(0,.02,.03))
        self.b[17]['open'] = 106.
        self.b[1]['close'] = 96.
        self.b[2]['close'] = 105.
        n,arm,cap = calibrate(self.b,{},[1],16)
        self.assertEqual(n,1)
        self.assertAlmostEqual(arm,(.05-.0007*2.05+.1)/6)
        self.assertAlmostEqual(cap,(.04+.0007*1.96+.15)/6)

    def test_funding_and_cost(self):
        rates = {b['time']:.001 for b in self.b}
        self.assertAlmostEqual(list(path(self.b,rates,3,5))[-1],-.0024)
        r = paired(self.b,rates,[3],16,.02,.03)['fixed'][0]
        self.assertAlmostEqual(r['funding'],16.)
        self.assertAlmostEqual(r['net'],-17.4)
        self.assertAlmostEqual(r['stress'],-18.8)

    def test_first_trigger(self):
        self.assertEqual(triggers([.04,.02,-.04,0],.02,.03),
                         dict(fixed=4,protect=2,cap=3,both=2))

    def test_gap_and_no_lookahead(self):
        self.b[1]['close'] = 96.
        self.b[2]['open'] = 90.
        r = paired(self.b,{},[1],16,.02,.03)['cap'][0]
        self.assertAlmostEqual(r['net'],-101.33)
        self.b[5]['close'] = 200.
        self.assertEqual(r,paired(self.b,{},[1],16,.02,.03)['cap'][0])

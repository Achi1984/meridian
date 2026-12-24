import unittest
import numpy as np
from register import weekly, plan, holm, CAL
from day7 import settlement
from paper import stamp


class Checks(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(CAL),262)
        x = weekly(['2021-12-05','2021-12-06'],[2,-1])
        self.assertEqual(list(x[:3]),[2,-1,0])

    def test_bounds(self):
        with self.assertRaises(ValueError):
            weekly(['2026-12-01'],[2])
        with self.assertRaises(ValueError):
            stamp(1798761600000)

    def test_holm(self):
        np.testing.assert_allclose(holm([.05,.001,.05,.9]),[.15,.004,.15,.9])
        with self.assertRaises(ValueError):
            holm([np.nan])

    def test_plan(self):
        self.assertEqual(plan(85,.2)[1],418)
        self.assertGreater(plan(200,.2)[1],plan(85,.2)[1])

    def test_missing(self):
        self.assertTrue(np.isnan(settlement([[0,1,0,1],[120,1,0,1]],1)))


if __name__=='__main__':
    unittest.main()

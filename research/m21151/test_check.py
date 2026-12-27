import unittest
from check import audit, band, drawdown


class DailyAudit(unittest.TestCase):
    def test_from_start(self):
        self.assertAlmostEqual(drawdown([1000,800,1100,900]),20)

    def test_constant_advantage(self):
        for width in (1,3):
            self.assertEqual(band([3.]*7,width),(3.,3.))

    def test_month_end_and_limit(self):
        rows = [('2020-01-01',600.,300.,1000.,.4),
                ('2020-01-02',600.,400.,1000.,.4+1e-12),
                ('2020-02-01',600.,390.,1000.,.41)]
        x = audit(rows)
        self.assertEqual(x['months'],2)
        self.assertAlmostEqual(x['dd_pct'],10)
        self.assertEqual(x['over_days'],1)
        self.assertEqual(x['net'],-10)
        self.assertEqual(x['ex5'],-10)
        self.assertAlmostEqual(x['sat_share'],100)
        self.assertFalse(x['passed'])

    def test_defensive_offset(self):
        rows = [('2020-01-01',590.,430.,1000.,.1),
                ('2020-02-01',600.,400.,1000.,.1)]
        x = audit(rows)
        self.assertAlmostEqual(x['core_share'],-50)
        self.assertAlmostEqual(x['sat_share'],150)
        self.assertAlmostEqual(x['ex5'],-20)

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            audit([('2020-01-01',600.,400.,0.,.5)])

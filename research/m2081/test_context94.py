import csv,unittest
from datetime import timedelta
from pathlib import Path
import context94 as c

T=1707783300000
M=c.MIN

class Context(unittest.TestCase):
    def test_prior_only(self):
        rates={T-M:.0001,T:100,T+M:200}
        self.assertEqual(c.prior_rate(rates,T),(T-M,1.))

    def test_stale(self):
        self.assertEqual(c.prior_rate({T-482*M:1},T),(None,None))

    def test_oi_lag(self):
        self.assertAlmostEqual(c.prior_oi({T-65*M:200,T-5*M:220,T:1},T),10.)
        self.assertIsNone(c.prior_oi({T-65*M:200,T:300},T))
        self.assertIsNone(c.prior_oi({T-65*M:0,T-5*M:100},T))

    def test_no_fill(self):
        d=c.day(T)
        self.assertIsNone(c.prior_qqq({d-timedelta(days=2):1,d:2},T))
        self.assertEqual(c.prior_qqq({d-timedelta(days=1):3},T),3)

    def test_lock(self):
        for fn in (c.prior_qqq,c.prior_oi,c.prior_rate):
            with self.assertRaises(ValueError):
                fn({},c.END)

    def test_denominators(self):
        with Path(__file__).with_name('context94.csv').open() as f:
            rows=list(csv.DictReader(f))
        for bp in ('7','14'):
            for feat,n in [('oi_1h_pct',116),('funding_bp',430),('qqq_prev_day_pct',311)]:
                subset=[r for r in rows if r['bp']==bp and r['feature']==feat]
                self.assertEqual(sum(int(r['entries']) for r in subset),430)
                self.assertEqual(sum(int(r['available']) for r in subset),n)
                self.assertEqual(sum(int(r['missing']) for r in subset),430-n)

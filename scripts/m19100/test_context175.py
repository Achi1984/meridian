import math
import unittest
from history import LOCK
from context175 import before,aggregates,PEERS,START,DAY,WEEK,QUARTER


class Context(unittest.TestCase):
    def setUp(self):
        self.t=START+4*WEEK
        self.market={sym:{d:(1.,1.) for d in range(self.t-WEEK,self.t,DAY)}
                     for sym in ('BTC',*PEERS)}
        self.quotes={d:2. for d in range(self.t-WEEK,self.t,QUARTER)}

    def test_exact_windows(self):
        for sym in ('BTC','ETH','DOGE'):
            self.market[sym][self.t-DAY]=(1.,2.)
        r=before(self.t,self.market,self.quotes)
        self.assertEqual(r['prior_positive5'],2)
        self.assertEqual(r['prior_btc_pct'],100.)
        self.assertEqual(r['prior_algo_usdt'],1344.)
        self.assertAlmostEqual(r['prior_daily_vol_pct'],100*math.log(2)/math.sqrt(7))
        self.quotes[self.t]=999
        self.market['BTC'][self.t]=(1.,100.)
        self.assertEqual(r,before(self.t,self.market,self.quotes))

    def test_bad_grid_and_year(self):
        for t in (self.t+DAY,LOCK):
            with self.assertRaises(ValueError):
                before(t,self.market,self.quotes)
        del self.quotes[self.t-QUARTER]
        with self.assertRaises(KeyError):
            before(self.t,self.market,self.quotes)

    def test_aggregate(self):
        r=before(self.t,self.market,self.quotes)
        rows=[dict(**r,group='top5',phase='bull',net=n) for n in (1,2,3,4,50)]
        rows.append(dict(**r,group='other',phase='sideways',net=-1))
        best,rest=aggregates(rows)
        self.assertEqual((best['bull'],best['net_median'],best['net_mean']),(5,3,12))
        self.assertEqual(rest['sideways'],1)

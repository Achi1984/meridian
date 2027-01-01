import unittest
from statistics import median,stdev
import pandas as pd
import numpy as np
from phase46 import classify, report


class Phases(unittest.TestCase):
    def test_past_only(self):
        p=pd.Series(np.exp(np.sin(np.arange(110)*.12)))
        labels=classify(p)
        k=85
        r=[p[i]/p[i-1]-1 for i in range(1,k)]
        vols=[stdev(r[i-20:i]) for i in range(20,len(r)+1)]
        want=('up' if p[k-1]>p[k-64] else 'nonpositive')
        want+='_high' if vols[-1]>median(vols[:-1]) else '_normal'
        self.assertEqual(labels[k],want)
        p.iloc[k:]*=20
        self.assertEqual(classify(p)[k],want)

    def test_ties(self):
        x=classify(pd.Series([1.]*80))
        self.assertTrue(x.iloc[:64].isna().all())
        self.assertEqual(x.iloc[64],'nonpositive_normal')

    def test_reconcile(self):
        table,results=report()
        self.assertEqual((len(table),len(results)),(32,8))
        ref=pd.read_csv('re_result.csv')
        for s in results.itertuples():
            def subset(df):
                return df[(df.era==s.era)&(df.lag==s.lag)&(df.cost==s.cost)]
            rows=subset(table)
            self.assertEqual(rows.intervals.sum(),s.intervals)
            self.assertAlmostEqual(s.opening_log_bp+rows.relative_log_bp.sum(),s.full_log_bp)
            for name,end in [('RE81',s.end81),('RE134',s.end134)]:
                self.assertAlmostEqual(subset(ref).set_index('model').loc[name,'end_usd'],end)
            for x in rows.itertuples():
                self.assertAlmostEqual(1e4*np.log(x.omit134/x.omit81),s.full_log_bp-x.relative_log_bp)

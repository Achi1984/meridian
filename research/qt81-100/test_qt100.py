from io import StringIO
from datetime import timedelta
import unittest
import json
import numpy as np
import pandas as pd
from study100 import analyze,align,trend,metrics,eligibility,factors
from forward100 import START,WEEK,HEADER,PIN,evaluate


def sample(n,rate=.01):
    rows=[','.join(HEADER)]
    for i in range(n):
        d=(START+i*WEEK).strftime('%Y-%m-%dT00:00:00Z')
        rows.append(f'{d},{PIN},{rate},-0.01')
    return StringIO('\n'.join(rows))


class Forward(unittest.TestCase):
    def test_baseline(self):
        r=evaluate(sample(0),START-WEEK)
        self.assertIsNone(r['kelly'])
        self.assertIsNone(r['residual_usd'])
        self.assertAlmostEqual(evaluate(sample(1),START+WEEK,r)['raw_usd'],990)

    def test_freeze(self):
        r=evaluate(sample(1),START+WEEK)
        with self.assertRaises(ValueError):
            evaluate(sample(2,.03),START+2*WEEK,r)
        with self.assertRaises(ValueError):
            evaluate(sample(0),START,r)

    def test_invalid(self):
        for data in [sample(0),sample(2),sample(1,-1),sample(1,float('nan')),
                     StringIO(sample(1).getvalue().replace(PIN,'fake')),
                     StringIO(sample(1).getvalue().replace('01-05','01-06'))]:
            with self.assertRaises(ValueError):
                evaluate(data,START+WEEK)

    def test_first_complete(self):
        with self.assertRaises(ValueError):
            evaluate(sample(1),START+WEEK-timedelta(seconds=1))
        self.assertIsNone(evaluate(sample(31),START+31*WEEK)['kelly'])
        r=evaluate(sample(32),START+32*WEEK)
        self.assertEqual(r['kelly']['raw'][0]['n'],1)
        json.dumps(r,allow_nan=False)


class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=analyze()

    def test_sources(self):
        m=self.t['momentum'].query("case=='net'").set_index('model')
        self.assertAlmostEqual(m.loc['residual','end_usd'],1637.8007503511756)
        self.assertAlmostEqual(m.loc['raw','end_usd'],1183.311711828465)
        np.testing.assert_allclose(m.long_net_usd+m.short_net_usd,m.end_usd-1000)
        np.testing.assert_allclose(m.gross_usd-m.execution_usd-m.funding_paid_usd,m.end_usd-1000)

    def test_timing(self):
        r=[.01]*30+[-.95,-.95,.05]
        f=factors(r)
        self.assertTrue(np.isnan(f[:31]).all())
        self.assertEqual(f[31],.25)
        self.assertEqual(f[32],0)
        self.assertEqual(factors(r[:30]+[.20]*3)[31],f[31])

    def test_calendar(self):
        nav=pd.DataFrame({'a':[1.,2.,4.,8.]},index=pd.to_datetime(
            ['2027-01-04','2027-01-05','2027-01-11','2027-01-12']))
        dates=pd.DatetimeIndex([START])
        self.assertEqual(align(nav,dates).a.iloc[0],3.)
        with self.assertRaises(ValueError):
            align(nav.iloc[1:],dates)
        with self.assertRaises(ValueError):
            align(nav.drop(nav.index[2]),dates)

    def test_trend(self):
        a=self.t['monthly']
        self.assertEqual(len(a),532)
        self.assertEqual(len(self.t['trend']),16)
        self.assertTrue((a.start<a.end).all())
        x=pd.DataFrame({'a':[1.,2.]},index=pd.to_datetime(['2024-01-02','2024-02-01']))
        with self.assertRaises(ValueError):
            trend(x,pd.Series(dtype=float))

    def test_drift(self):
        r=metrics([-.2,.25],[0.,0.])
        self.assertAlmostEqual(r['dd_pct'],10)
        self.assertAlmostEqual(r['end_usd'],1000)
        self.assertIsNone(r['correlation'])
        with self.assertRaises(ValueError):
            metrics([.1],[float('nan')])

    def test_scenarios(self):
        self.assertEqual(len(self.t['diversification']),16)
        self.assertEqual(len(self.t['marks']),212)
        self.assertEqual(self.t['weekly'].factor.notna().sum(),88)
        self.assertTrue(self.t['weekly'].factor.dropna().between(0,.25).all())

    def test_paper(self):
        d=eligibility()
        self.assertEqual(sum(d['account_status'].values()),155)
        self.assertIsNone(d['combined_live_size'])
        self.assertIsNone(d['algo_size'])

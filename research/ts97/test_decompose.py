import unittest
import pandas as pd
import numpy as np
from extract import switches
from decompose import effects,run,ROOT,MODELS

class Components(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.deltas=run()

    def test_locked_cases(self):
        for name,actual in [('cases',self.cases),('effects',self.deltas)]:
            self.assertEqual(len(actual),32)
            expected=pd.read_csv(ROOT/(name+'.csv'))
            pd.testing.assert_frame_equal(actual,expected,rtol=0,atol=5.1e-9)

    def test_source_reference(self):
        ref=pd.read_csv(ROOT/'../ts84/results.csv')
        orig=ref[ref.model=='RE134'].reset_index(drop=True)
        a=self.cases[self.cases.model=='E1B1'].reset_index(drop=True)
        self.assertEqual(len(orig),8)
        pd.testing.assert_frame_equal(a.assign(model='RE134'),orig,rtol=0,atol=5.1e-9)

    def test_switches(self):
        original={0:(.5,.4,1.,.8,.1,.2),12:(1.,.3,0.,.9,.7,.5)}
        self.assertEqual(switches(original,1,1),original)
        for etf in (0,1):
            for btc in (0,1):
                for i,row in switches(original,etf,btc).items():
                    self.assertEqual(row[0],original[i][0] if etf else .75)
                    self.assertEqual(row[2],original[i][2] if btc else 0.)
                    self.assertEqual(row[1],original[i][1])
                    self.assertEqual(row[3:],original[i][3:])

    def test_interaction(self):
        x=effects(1,3,4,8)
        self.assertEqual((x['interaction'],x['etf_average'],x['btc_average']),(2,4,3))
        d=self.deltas
        np.testing.assert_allclose(d.etf_average+d.btc_average,d.full_minus_fixed,rtol=0,atol=1e-10)
        np.testing.assert_allclose(d.interaction,d.btc_with_etf-d.btc_without_etf,rtol=0,atol=1e-10)

    def test_stress_reversal_and_drawdowns(self):
        d=self.deltas
        x=d[(d.era=='late')&(d.metric=='cagr')]
        self.assertEqual(list(x.cost),['base','base','stress','stress'])
        self.assertEqual(list(x.full_minus_fixed>0),[True,True,False,False])
        self.assertTrue((d[d.metric=='drawdown'].full_minus_fixed<0).all())

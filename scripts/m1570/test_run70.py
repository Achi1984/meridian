import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from run70 import timing,staged

class Replay(unittest.TestCase):
    def test_closed_hours(self):
        p=[100.]*120
        p[6]=105.
        oi=[100.]*120
        oi[6]=99.
        v=[1.]*120
        v[5]=2.
        self.assertEqual(timing(p,oi,v),(7,113))
        v[5],v[6]=1.,5.
        self.assertEqual(timing(p,oi,v)[0],120)
        oi[6]=None
        self.assertLess(timing(p,oi,v)[1],113)

    def test_thirds(self):
        b=np.full((120,4),100.)
        b[1:]=90
        b[2:]=80
        b[3:]=70
        row=(SimpleNamespace(entry=100.,exit=70.),b,np.zeros(121),None,0)
        curve,m,_=staged(row,120,7,0)
        self.assertEqual(m['parts'],2)
        self.assertAlmostEqual(m['price'],250*(.2+.3+.3)/3)
        self.assertAlmostEqual(curve[-1],m['net'])
        b[2]=115
        curve,m,why=staged(row,120,7,0)
        self.assertEqual((why,m['parts']),('stop',0))

    def test_all_ledgers(self):
        for r in pd.read_csv('summary.csv').itertuples():
            z=pd.read_csv('ledger_'+r.rule+'.csv')
            self.assertTrue((z.day<'2026-11-26').all() and z.slots.max()<=4)
            self.assertEqual(r.n,len(z))
            np.testing.assert_allclose(z.net,z.price+z.credit-z.fees,atol=3e-8)
            self.assertAlmostEqual(r.net,z.net.sum(),5)
        z=pd.read_csv('ledger_switch.csv')
        self.assertTrue((z.query('side==1').age==30).all())
        x=pd.read_csv('ledger_dynamic.csv').query("reason=='warning'")
        t=x.merge(pd.read_csv('coverage.csv'),on=['coin','day'],validate='one_to_one')
        self.assertEqual(len(t),len(x))
        self.assertTrue((t.hour==t.new_hour).all())

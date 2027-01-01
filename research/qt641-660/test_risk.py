import unittest
from risk660 import cap,allocate,pd
from tape660 import take

class Test(unittest.TestCase):
    def test_caps(self):
        self.assertEqual(cap(1,0,2),.25)
        self.assertEqual(cap(1,.5,1),0)
        self.assertEqual(cap(-1,0,2),.5)
        with self.assertRaises(ValueError):
            cap(1.1,0,1)

    def test_later(self):
        t=pd.date_range('2026-01-01',periods=2,freq='15min')
        a=pd.DataFrame(dict(start=t,symbol=['ALGO','DOT'],limit=1.,maker=1.))
        rho=pd.Series([.5,.6],index=t)
        x=list(allocate(a,rho))
        self.assertEqual(x[0]['allocation'],.5)
        self.assertAlmostEqual(x[1]['allocation'],.125)
        a.loc[0,'limit']=float('nan')
        self.assertEqual(list(allocate(a,rho))[1]['allocation'],.5)

    def test_simultaneous(self):
        t=pd.Timestamp('2026-01-01')
        a=pd.DataFrame(dict(start=t,symbol=['ALGO','DOT'],limit=[1.,float('nan')],maker=[1.,0.]))
        x=list(allocate(a,pd.Series([1.],index=[t])))
        self.assertEqual([r['allocation'] for r in x],[.25,.25])

    def test_tape(self):
        a=pd.DataFrame(dict(price=[2.,4.],qty=[2.,3.]))
        self.assertEqual(take(a,5,True),(2.25,5.))
        self.assertEqual(take(a,9,False),(5.,16.))

    def test_baseline(self):
        d=pd.read_csv('risk.csv').query("cost==1 and case=='all'")
        self.assertAlmostEqual(d[d.arm=='base'].kelly.item(),9.532723479)
        self.assertAlmostEqual(d[d.arm=='dot'].kelly.item(),4.43286308)

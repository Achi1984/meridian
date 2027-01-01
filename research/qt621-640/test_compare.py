import unittest
from compare640 import data,select,rms,pd,account

class Test(unittest.TestCase):
    def test_rms(self):
        self.assertAlmostEqual(rms([(.25,0),(.1,2),(0,1)]),.1/2**.5)
        self.assertEqual(rms([]),0)
    def test_filters(self):
        a=data().query("cost==1 and symbol in ['ALGO','DOT']")
        x=select(a,'dot')
        self.assertEqual((x.symbol=='ALGO').sum(),289)
        self.assertEqual((x.symbol=='DOT').sum(),113)
        self.assertTrue(select(a,'strong').residual.gt(0).all())
        self.assertAlmostEqual(next(account(a))['kelly'],9.532723479)
    def test_prefix(self):
        a=select(data().query("cost==1 and symbol in ['ALGO','DOT']"),'dot')
        self.assertEqual(list(account(a[a.year<2026]))[1:],list(account(a))[1:-1])

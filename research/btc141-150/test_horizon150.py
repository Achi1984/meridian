import unittest
from horizon150 import H,net,schedule,pd


class Tests(unittest.TestCase):
    def test_strict_clock(self):
        dates=pd.date_range('2026-01-01',periods=10,freq='h')
        self.assertEqual(list(schedule(dates,240)),[dates[0],dates[5]])

    def test_carry(self):
        for s in (-1,1):
            r={'side':s,'exit':100,'carry':1,'floor11':3*(s-.0061)*100}
            self.assertAlmostEqual(net(r,100,11,11),3*(-.0022-s*.01))

    def test_floor(self):
        for s in (-1,1):
            self.assertEqual(net({'side':s,'floor11':-500},100,11,11),-1.)

    def test_alignment(self):
        a=pd.read_csv('matched.csv')
        for h in H:
            z=a[a.h==h]
            self.assertEqual(len(z),68)
            b=pd.read_csv(f'h{h}.csv')
            self.assertTrue((b.down==(b.oi15<b.oi05)).all())
            self.assertTrue((b.favorable==(b.side*b['last']<0)).all())
            self.assertTrue((b.payments<=2).all())
            common=b.merge(z,on='time')
            self.assertTrue((common.r11_x==common.r11_y).all())

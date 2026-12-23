import unittest
from study import times,window,account,positions
import numpy as np


class Model(unittest.TestCase):
    def setUp(self):
        self.r=dict(distance=.05,risks=1,btc_weight=.4)
        self.w=[[100.]*14,[100.]*1711,[(h*60,8,.001) for h in range(-8,33,8)]]

    def test_dst(self):
        self.assertEqual(times('2025-03-17'),dict(utc=0,futures=-120,europe=480,us=810))
        self.assertEqual(times('2025-01-13'),dict(utc=0,futures=-60,europe=480,us=870))
        self.assertEqual(times('2025-07-14')['europe'],420)

    def test_budget(self):
        p=positions(1000,[self.r]*3,'both')
        np.testing.assert_allclose(p,[30,45,-25,-25,-25])
        self.assertAlmostEqual(abs(positions(1000,[self.r],'both')).sum(),50)

    def test_steps(self):
        for i,k in enumerate([1,.75,.5,.25,0,0]):
            self.assertAlmostEqual(positions(1000,[dict(self.r,risks=i)],'tier')[1],100*k/3)

    def test_funding(self):
        self.assertAlmostEqual(window(self.w,0)[1][-1],.001)
        self.assertAlmostEqual(window(self.w,-120)[1][-1],.002)
        self.assertAlmostEqual(window(self.w,870)[1][-1],.002)
        del self.w[2][2]
        with self.assertRaises(ValueError):
            window(self.w,0)

    def test_exit(self):
        self.w[0][-1]=110
        self.assertAlmostEqual(window(self.w,870)[2],1.1)
        self.w[1][-1]=None
        with self.assertRaises(ValueError):
            window(self.w,870)

    def test_account(self):
        m=np.ones((5,721))
        day=('x','early',[self.r]*3,dict(utc=(m,m*0,np.ones(5))),True,False)
        self.assertAlmostEqual(account([day],'utc','eth',.001)[0]['net'],-.4)
        self.assertAlmostEqual(account([day],'utc','mix',.002)[0]['net'],-.8)
        self.assertEqual(account([day],'utc','mix',.002,['x'])[0]['n'],0)
        m[2:,20]=11
        self.assertTrue(account([day],'utc','eth',.001)[0]['liq'])

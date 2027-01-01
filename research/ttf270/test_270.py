import unittest
from study270 import *


class Checks(unittest.TestCase):
    def setUp(self):
        self.b = [[10,11,9,10,100,50] for _ in range(25)]
        self.a = [[10,12,8,10,100,50] for _ in range(25)]
        self.a[14:21] = [[10,11,9,10.5,120,70] for _ in range(7)]

    def test_before_breakout(self):
        self.assertTrue(features(self.a,self.b,21)['accum'])
        self.a[20][1] = self.a[20][3] = 12.1
        self.assertFalse(features(self.a,self.b,21)['accum'])

    def test_equal_share(self):
        for r in self.a[14:21]:
            r[5] = 60
        f = features(self.a,self.b,21)
        self.assertTrue(f['accel'])
        self.assertFalse(f['flow'])

    def test_equal_volume(self):
        for r in self.a[14:21]:
            r[4] = 100
        self.assertFalse(features(self.a,self.b,21)['flow'])

    def test_equal_width(self):
        for r in self.a[14:21]:
            r[1],r[2] = 12,8
        self.assertFalse(features(self.a,self.b,21)['accum'])

    def test_no_future(self):
        r = features(self.a,self.b,21)
        self.a[21] = [100,120,80,110,1000,900]
        self.assertEqual(r,features(self.a,self.b,21))

    def test_breakout(self):
        self.a[6][3] = 12
        self.a[7][3] = 13
        self.assertIsNone(breakout(self.a,0,12))
        self.assertEqual(breakout(self.a,1,12),7)

    def test_low_history(self):
        with self.assertRaises(ValueError):
            features(self.a,self.b,20)

    def test_no_overlap(self):
        self.assertEqual(list(entries({i:0 for i in range(BEGIN,BEGIN+21)})),[BEGIN,BEGIN+7,BEGIN+14])

    def test_fees(self):
        self.assertAlmostEqual(net(10,10,21),.9979/1.0021-1)
        self.assertAlmostEqual(net(10,15,0),.5)

    def test_rollover(self):
        d = {'A':[[10,11,9,10,1,.5] for _ in DAYS]}
        trades = {BEGIN:('A',{}),BEGIN+7:('A',{})}
        result,curve = account(d,trades,7,0)
        self.assertEqual(result['end'],round(1000*(.9993/1.0007)**2,2))
        self.assertAlmostEqual(curve[14],1000*(.9993/1.0007)**2)
        self.assertEqual(len(curve),1826)

    def test_delayed_exit(self):
        d = {'A':[[10,11,9,10,1,.5] for _ in DAYS]}
        d['A'][-1][0] = 12
        trades = {LIMIT-1:('A',{})}
        self.assertEqual(account(d,trades,0,1)[0]['end'],1200)
        self.assertEqual(account(d,trades,0,0)[0]['end'],1000)

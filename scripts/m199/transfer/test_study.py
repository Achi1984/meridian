from study import M,duration,metrics,account,audit,utc
import unittest

class Test(unittest.TestCase):
    def setUp(self):
        self.b=[dict(time=1704067200000+(i-1)*15*M,open=100.,close=100.) for i in range(80)]
    def test_strict_decision(self):
        b=self.b
        b[15]['close']=101.
        self.assertEqual(duration(b,0,100.,True),32)
        self.assertEqual(duration(b,0,100.,False),16)
        b[13]['close']=101.
        self.assertEqual(duration(b,0,100.,True),16)
        b[13]['close']=99.
        self.assertEqual(duration(b,0,101.,True),16)
    def test_missing_oi(self):
        self.assertEqual(duration(self.b,0,100.,None),16)
        self.b[15]["close"]=101.
        self.assertIsNone(duration(self.b,0,100.,None))
    def test_slot(self):
        rows=[(0,100.,32),(16,100.,32),(32,100.,16)]
        for rule,count in [('wait',3),('oi',2)]:
            summary,ts=account('X',self.b,{},rows,rule,7)
            self.assertEqual(summary['trades'],count)
            self.assertGreater(audit(self.b,{},rows,rule,7,ts),0)
    def test_funding(self):
        b=self.b
        r={b[0]['time']:.1,b[1]['time']:.002,b[16]['time']:-.001,b[17]['time']:.01}
        _,ts=account('X',b,r,[(0,100.,32)],'wait',7)
        self.assertAlmostEqual(ts[0]['net'],-2.4)
        self.assertAlmostEqual(audit(b,r,[(0,100.,32)],'wait',7,ts),.27)
    def test_week(self):
        ts=[dict(signal=self.b[i]['time'],net=v,duration=16) for i,v in enumerate([5.,-3.,1.,-2.])]
        self.assertEqual(metrics(ts)['no3'],-5.)
        self.assertEqual(metrics(ts)['no5w'],-4.)
        ts[0]['signal']=self.b[1]['time']
        self.assertEqual(metrics(ts)['no5w'],0.)
    def test_lock(self):
        with self.assertRaises(ValueError):utc(1798758000000)

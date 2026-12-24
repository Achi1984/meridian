import unittest
from study import event,net,load,summarize


class TestSignal(unittest.TestCase):
    def setUp(self):
        self.b=[(100,101,99,100,10)]*40
        self.btc=self.b.copy()

    def test_decision(self):
        self.b[20]=(100,102,99,101,1)
        r=event(self.b,self.btc,{},5)
        self.assertTrue(r['longer'])
        self.b[21]=(98,110,97,105,1)
        self.b[37]=(115,115,112,113,1)
        s=event(self.b,self.btc,{},5)
        self.assertEqual(r['longer'],s['longer'])
        self.assertAlmostEqual(s['half'],(s['fixed']+s['dynamic'])/2)

    def test_filter(self):
        self.btc[4]=(100,101,98,99,1)
        self.assertFalse(event(self.b,self.btc,{},5)['accept'])
        self.b[4]=(100,102,98,99,1)
        self.assertEqual(event(self.b,self.b,{},5)['filtered_dynamic'],0)

    def test_costs(self):
        self.assertAlmostEqual(net(self.b,{5:.1,21:.001,22:.1},5,16,.0007),-2.4)
        self.assertAlmostEqual(event(self.b,self.btc,{},5)['stress_fixed'],-2.8)

    def test_scope(self):
        with self.assertRaises(ValueError):
            load(None,'ENA','2027-01')

    def test_group(self):
        rows=[dict(week=str(i),entry=str(i),fixed=i-2,stress_fixed=i-3) for i in range(6)]
        self.assertEqual(summarize(rows,'fixed')['ex5'],-2)

    def test_missing_rate(self):
        with self.assertRaises(ValueError):
            net(self.b,{10:None},5,16,.0007)

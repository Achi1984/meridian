import unittest
from study import describe,orders,simulate,evaluate,guard,M
class Study(unittest.TestCase):
    def setUp(self):
        self.b=[dict(open=100,high=100,low=100,close=100,volume=1) for _ in range(250)]
        self.prev=dict(volume=15,low=99)
        self.t=1704067200000
    def desc(self):return describe(self.b,self.prev)
    def test_limit(self):
        self.b[0]['low']=99.5
        self.b[1].update(low=98,volume=0)
        self.b[4]['low']=99
        self.b[5]['low']=98
        self.assertEqual(orders(self.desc(),self.b,'ladder',0),[(4,99.5,.5)])
        self.b[4]['low']=98
        self.assertEqual(orders(self.desc(),self.b,'ladder',0),[(4,99.5,.5),(4,99,.5)])
    def test_lookahead(self):
        self.b[4].update(low=98,high=102,close=101)
        self.b[5].update(open=110,low=90,high=111,close=90,volume=200)
        self.b[240]['high']=200
        d=self.desc()
        self.assertTrue(d['up'] and d['recover'] and d['upper'])
        self.assertFalse(d['volume'] or d['fail'])
        self.assertEqual((d['peak'],d['trough']),(6,6))
        self.assertEqual(orders(d,self.b,'up',6),[(6,100,1)])
    def test_funding(self):
        x,_=evaluate(self.t-M,self.b,{self.t:.001},[(0,100,1)],1,1,7,1000)
        self.assertAlmostEqual(x['net'],-2.4)
        x,_=evaluate(self.t-M,self.b,{self.t:.001},[(1,100,1)],1,2,7,1000)
        self.assertAlmostEqual(x['net'],-1.4)
    def test_slot(self):
        self.b[240]['volume']=0
        data={self.t+j*M:(self.desc(),self.b) for j in (240,15,0)}
        self.assertEqual(simulate(data,{self.t+480*M:0.},'base',7)[0]['blocked'],1)
        self.assertEqual(simulate(data,{self.t+480*M:0.},'base',7,liquid=True)[0]['blocked'],2)
        self.assertEqual(simulate(data,{self.t+480*M:0.},'ladder',7)[0]['unfilled'],3)
    def test_lock(self):
        with self.assertRaises(ValueError):guard(1798758000000)

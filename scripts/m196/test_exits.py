from exits import *
import unittest
class Test(unittest.TestCase):
    def setUp(self):
        self.b=[dict(open=100,close=100,volume=1) for i in range(500)]
    def test_strict(self):
        self.assertEqual(rules(self.b)['e20'],240)
        self.b[14]['close']=self.b[19]['close']=99
        self.b[20]['close']=105
        self.assertEqual(rules(self.b)['e20'],20)
        self.b[14]['close']=98
        self.assertEqual(rules(self.b)['e20'],240)
    def test_execution(self):
        self.b[20]['volume']=0
        self.assertEqual(schedule(self.b,dict(e20=20),'e20',0),(0,21,21,1))
        self.assertEqual(schedule(self.b,dict(half=30),'half',1),(0,31,240,.5))
        self.assertEqual(schedule(self.b,dict(extend=240),'extend',1),(0,241,241,1))
    def test_half(self):
        self.b[30]['open']=102
        self.b[240]['open']=99
        a,path=trade(1704067200000,self.b,{},(0,30,240,.5),7,1000)
        self.assertAlmostEqual(a['net'],5-2005*.0007)
        self.assertAlmostEqual(path[31],10-1510*.0007)
        self.assertAlmostEqual(path[-1],a['net'])
    def test_slot(self):
        t=1704067200000
        data={t+i*M:({},self.b) for i in [0,15,30]}
        plans={k:dict(e20=20,half=30) for k in data}
        self.assertEqual(account(data,{},plans,'e20',7,0)[0]['n'],2)
        self.assertEqual(account(data,{},plans,'half',7,0)[0]['n'],1)

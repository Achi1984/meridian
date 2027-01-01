from portfolio360 import load,replay,weight
import unittest

class Tests(unittest.TestCase):
    def setUp(self):
        self.a,self.grid=load()
        self.x=self.grid[245,11]

    def test_previous(self):
        r,_=replay(self.a,self.grid[20,11],'early',11)
        self.assertAlmostEqual(r['fixed'],1008.87882693)

    def test_one_budget(self):
        pos={d:[.1]*3 for d in self.x}
        _,rows=replay(self.a,pos,'wait',11)
        self.assertEqual(rows[0]['prior'],37)
        self.assertEqual(rows[0]['margin'],10)
        self.assertEqual(rows[0]['notional'],30)
        self.assertEqual(rows[0]['kelly'],1001)
        self.assertEqual(weight([.1]*29),0)

    def test_no_future_return(self):
        _,r=replay(self.a,self.x,'outside',11)
        last=next(i for i in reversed(range(len(r))) if r[i]['eligible'])
        self.x[r[last]['date']]=[1.]*3
        _,v=replay(self.a,self.x,'outside',11)
        self.assertEqual(r[:last],v[:last])
        self.assertEqual(r[last]['weight'],v[last]['weight'])

    def test_early_independent(self):
        t,_=replay(self.a,self.grid[20,11],'early',11)
        self.a['state']='inside'
        u,_=replay(self.a,self.grid[20,11],'early',11)
        self.assertEqual(t,u)

    def test_skip(self):
        t,rows=replay(self.a,self.x,'outside',11)
        self.assertEqual(t['n'],30)
        self.assertTrue(all(not r['margin'] for r in rows if r['state4h']=='inside'))

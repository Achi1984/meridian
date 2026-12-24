import unittest
from run80 import classify,stress,screen,NEW


class Rules(unittest.TestCase):
    def test_equal(self):
        for age in (364,365):
            for turn in (9999999,10000000):
                for vol in (.049,.05):
                    for btc in (-.01,0,.01):
                        for veto in (True,False):
                            x,_=classify(age,turn,vol,btc,veto)
                            self.assertEqual(x['joint'],veto and age==365 and turn==10000000 and vol==.049)
                            self.assertEqual(x['size'],sum([veto,btc<=0,vol==.05])>=2)

    def test_no_age(self):
        result,labels=classify(None,1e8,.03,.01,True)
        self.assertFalse(result['joint'])
        self.assertEqual(labels[0],'unknown')

    def test_overlap(self):
        f=[('A','w1',10),('B','w2',8),('C','w3',1),('C','w4',2),
           ('C','w5',3),('C','w6',-2),('A','w6',1)]
        out=stress(f,dict(w1=10,w2=8,w3=1,w4=2,w5=3,w6=-1))
        self.assertEqual((out['ex2'],out['ex5'],out['combined']),(4,-1,-2))

    def test_screen(self):
        rows=[dict(basket=b,rule=k,bp=f,delta=1,dd_pct=4,combined=1)
              for b in ('old','new','extra','fresh') for k in ('pause','oi',*NEW) for f in (7,14)]
        self.assertTrue(all(x['candidate'] for x in screen(rows)))
        for x in rows:
            if x['basket'] in ('old','new') and x['bp']==14:
                x['delta']=0
        self.assertFalse(any(x['candidate'] for x in screen(rows)))

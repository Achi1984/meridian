import unittest
from study165 import schedule,terms,replay


class CompetingSales(unittest.TestCase):
    def test_precedence(self):
        for k in (60,120):
            self.assertEqual(schedule((120,.5),k,True,False,'P'),[(k,1)])
        self.assertEqual(schedule((120,.5),180,True,False,'both'),[(120,.5)])
        self.assertEqual(schedule((None,0),None,False,False,'fade'),[])

    def test_residual_rounding(self):
        rows=[(10,300,.5,.5,10,True)]
        f={('ALGO',10):dict(phase='bull',first=180,strong=True,half=True,p=True,fade=False)}
        prices={('ALGO',10,bp,q):(t,r) for bp in (7,14) for q,t,r in ((.5,120,.1),(1,180,.2))}
        left,c=terms(rows,'ALGO',f,prices,14,'153+P',set())
        trades,_=replay(left,[],c,14,'adaptive','ALGO')
        self.assertEqual(trades,[(120,40.),(180,100.)])
        left,c=terms(rows,'ALGO',f,prices,14,'153+P',{10})
        trades,_=replay(left,[],c,14,'adaptive','ALGO')
        self.assertEqual(trades,[(120,40.),(300,250.)])

    def test_unknown_horizon(self):
        with self.assertRaises(ValueError):
            schedule((None,0),90,True,True,'fade')

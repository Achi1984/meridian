import unittest
from study170 import evaluate,CUT,ranking,DAY


class Study(unittest.TestCase):
    def test_inactive(self):
        self.assertEqual(evaluate('ETH','transfer',[],{},{}),[])

    def test_control_and_partial(self):
        row=(CUT,CUT+50000000,.1,.09,1,True)
        f={('ETH',CUT):dict(phase='bull',first=None,strong=False,half=True,p=False,fade=False)}
        marks={('ETH',CUT,bp,.5):(CUT+10000000,.02) for bp in (7,14)}
        out=evaluate('ETH','transfer',[row],f,marks)
        self.assertEqual(len(out),14)
        self.assertTrue(all(r['ex5'] is None for r in out))
        self.assertAlmostEqual(out[1]['net'],60/1.0007)
        self.assertLess(out[1]['delta'],0)
        self.assertEqual(out[4]['delta'],0)

    def test_six_weeks(self):
        rows=[(CUT+i*7*DAY,CUT+i*7*DAY+100,.01,.01,1,False) for i in range(6)]
        f={('ETH',r[0]):dict(phase='sideways',first=None,strong=False,half=False,p=False,fade=False)
           for r in rows}
        a=evaluate('ETH','transfer',rows,f,{})
        self.assertAlmostEqual(a[0]['ex5'],10/1.0007)
        self.assertEqual(sum(r['ex5_positive'] for r in ranking(a)),6)

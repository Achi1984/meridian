import unittest
from replay import select,RULES,hold,H,summary


class Protocol(unittest.TestCase):
    def test_no_pass(self):
        rows={k:dict(closed=31,stress=-1,without3=10,net=12) for k in RULES}
        rows['maker']['stress']=11
        self.assertEqual(select(rows),'cash')
        rows['btc']['stress']=1
        self.assertEqual(select(rows),'btc')
        rows['btc']['without3']=0
        self.assertEqual(select(rows),'cash')

    def test_hold(self):
        bars=[dict(time=i*H//4,open=100,high=101,low=99,close=100) for i in range(8)]
        r=hold(bars,{0:.01,H:.001},0,2*H)
        self.assertAlmostEqual(r['net'],-2.6)
        self.assertAlmostEqual(r['stress'],-4.2)
        passive=hold(bars,{0:.01,H:.001},0,2*H,-1)
        self.assertAlmostEqual(passive['net'],-.6)
        self.assertAlmostEqual(passive['funding'],1)

    def test_resets(self):
        r=dict(curve=[1]*24,net=1,top3=[1],closed=1,open=0,funding=0,fees=0,slippage=0,
               stress=1,posted=1,attempts=1,fills=1)
        result=summary([r]*4)
        self.assertEqual((result['without3'],result['net'],result['t']),(1,4,None))

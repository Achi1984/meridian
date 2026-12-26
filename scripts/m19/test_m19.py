import unittest
from ledger import *
from registry import reservations
from replay import signals, simulate
class Test(unittest.TestCase):
    def test_lock(self):
        guard(LOCK-1)
        self.assertEqual(LOCK,1798758000000)
        for t in (LOCK,LOCK+1,-1): self.assertRaises(ValueError,guard,t)
    def test_accounts(self):
        for side in [-1,1]:
            gross,fees,funding,net=settle(side,2,100,200,100,110,[(100,100,.9),(200,110,.01),(201,110,.9)],10)
            self.assertAlmostEqual(gross,20*side)
            self.assertAlmostEqual(fees,.42)
            self.assertAlmostEqual(funding,-2.2*side)
            self.assertAlmostEqual(net,17.8*side-.42)
    def test_invalid(self):
        for events in ([(1,100,0)]*2,[(1,100,float('nan'))],[(LOCK,100,0)]):
            self.assertRaises(ValueError,settle,1,1,1,2,10,20,events,7)
    def test_registry(self):
        a=dict(id='M19.01',owner='Codex',sources='#2606',stop_ms=LOCK)
        reservations([a])
        self.assertRaises(ValueError,reservations,[a,a])
        for bad in (dict(owner=''),dict(sources=' '),dict(stop_ms=LOCK+3600000)):
            self.assertRaises(ValueError,reservations,[dict(a,**bad)])
    def test_clock(self):
        b=[dict(time=i,open=100,high=100,close=100) for i in range(134)]
        v=[1]*134
        for i in (99,103,115,132):
            b[i].update(high=102,close=99)
            v[i]=1.5
        self.assertEqual(list(signals(b,v)),[100,104,116,133])
        rows=[]
        r=simulate('TEST',b,{},v,'OKX',7,rows)
        self.assertEqual([x['entry_ms'] for x in rows],[100,116])
        self.assertEqual(r['pending'],1)
        self.assertLess(rows[1]['qty'],rows[0]['qty'])
        self.assertRaises(ValueError,journal,'unused',rows+rows)

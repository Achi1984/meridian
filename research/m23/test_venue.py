import unittest
import numpy as np
from venue import validate,trade,compare,bridge190,DAY,STEP

T=bridge190.START+28*DAY+STEP


def panel(x,y):
    px={T:x,T+DAY:y}
    rates={}
    for i in (32,64,96):
        u=T-STEP+i*STEP
        px[u]=x
        rates[u]=.001
    return px,rates


class Venue(unittest.TestCase):
    def test_components(self):
        v=trade(*panel(100,105),T,T+DAY,7)
        np.testing.assert_allclose(v,[5,-.3,.1435,4.5565])
        np.testing.assert_allclose(trade(*panel(100,105),T,T+DAY,14),[5,-.3,.287,4.413])

    def test_missing_settlement(self):
        p,r=panel(100,105)
        r.pop(max(r))
        with self.assertRaises(KeyError):
            trade(p,r,T,T+DAY,7)

    def test_split(self):
        left={'ADA':panel(100,105)}
        right={'ADA':panel(100,106),'ETH':panel(100,104)}
        a=[[T,T+DAY,.045565,.04413,'ADA']]
        b=[[T,T+DAY,.035572,.034144,'ETH']]
        v=compare(a,b,left,right,7,'all')
        self.assertEqual((v['different_symbol'],v['same']),(1,0))
        self.assertAlmostEqual(v['venue_net'],.9993)
        self.assertAlmostEqual(v['selection_net'],-1.9986)
        self.assertAlmostEqual(v['total_delta'],-.9993)

    def test_overlap(self):
        left={'ADA':panel(100,105)}
        a=[[T,T+DAY,.045565,.04413,'ADA']]
        v=compare(a,a,left,left,14,'all')
        self.assertEqual((v['same'],v['venue_net'],v['selection_net']),(1,0,0))
        with self.assertRaises(ValueError):
            validate(a+a)

    def test_guard(self):
        start=bridge190.END-DAY+STEP
        with self.assertRaises(ValueError):
            validate([[start,start+DAY,0,0,'ADA']])

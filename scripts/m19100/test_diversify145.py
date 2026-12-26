import unittest
from history import LOCK
from diversify145 import compare,WEEK

T=1704067200000


def orders(side,values):
    return {(side,T+i*WEEK):[(T+i*WEEK+1,100,v)] for i,v in enumerate(values) if v is not None}


class Diversify(unittest.TestCase):
    def test_components(self):
        mix=orders('long',[-1,-3,1,1,3,4]) | orders('short',[2,1,-1,0,3,-2])
        fixed=orders('long',[-1,-3,1,1,3,3])
        r=compare(mix,fixed,T,T+8*WEEK)
        self.assertEqual((r['weeks'],r['joint_weeks'],r['helped'],r['offset']),(8,6,2,1))
        self.assertEqual(r['ex5_delta'],1)
        self.assertEqual(r['residual_sizing'],1)
        self.assertEqual(r['mix_minus_reserve'],r['residual_sizing']+r['short_total'])
        self.assertNotEqual(r['corr_joint'],r['corr_all'])

    def test_sparse(self):
        mix=orders('long',[0,-2]) | orders('short',[None,-1,2])
        r=compare(mix,{},T,T+5*WEEK)
        self.assertEqual((r['joint_weeks'],r['joint_losses']),(1,1))
        self.assertIsNone(r['corr_joint'])
        self.assertIsNone(r['ex5_delta'])

    def test_boundary_and_parts(self):
        mix={('long',T):[(T+1,10,2.),(T+WEEK,10,3.)]}
        self.assertEqual(compare(mix,{},T+1,T+WEEK)['mix_total'],2.)
        self.assertEqual(compare(mix,{},T+WEEK,T+2*WEEK)['mix_total'],3.)
        with self.assertRaises(ValueError):
            compare({}, {}, T, LOCK+1)
        with self.assertRaises(ValueError):
            compare({('long',T):[(LOCK,1,1)]},{},T,T+WEEK)

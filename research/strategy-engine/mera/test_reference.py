from unittest import TestCase
from reference import allocate, simulation, trade, TOL, D


class Check(TestCase):
    def test_constant_leg(self):
        a = list(map(D, range(1,27)))
        self.assertEqual(allocate([a,[D(2)]*26]), [D('.5'),D(0)])
        self.assertEqual(allocate([[D(2)]*26]), [D(0)])

    def test_haircut_even_for_one_eligible(self):
        a = list(map(D, range(1,27)))
        b = [v-D(50) for v in a]
        w = allocate([a,b])
        self.assertLess(abs(w[0]-D('.25')),TOL)
        self.assertEqual(w[1],0)

    def test_offsetting(self):
        a = list(map(D, range(1,27)))
        b = [2*v for v in reversed(a)]
        w = allocate([a,b])
        self.assertLess(abs(w[0]-D(2)/3),TOL)
        self.assertLess(abs(w[1]-D(1)/3),TOL)

    def test_both_directions(self):
        total = trade(D(1000), [D(600),D(400)], [D('.5')]*2, D('.0021'))
        self.assertEqual(total,D('999.58'))

    def test_flat(self):
        fee = D('.0007')
        pnl,dd = simulation([[D(1)]]*21,[[D(0)]]*21,7)
        expected = 1000*(1-fee)/(1+fee)-1000
        self.assertLess(abs(pnl-expected),TOL)
        self.assertLess(abs(dd+expected/10),TOL)

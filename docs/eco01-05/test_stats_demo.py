import itertools
import math
import random
import unittest
from unittest.mock import patch
import stats_demo as s


class SyntheticChecks(unittest.TestCase):
    def test_circular(self):
        path = list(s._indices(random.Random(0),5,0))
        self.assertEqual(path,[3,4,0,1,2])

    def test_variance_by_enumeration(self):
        # Exhaustive stationary bootstrap paths on three observations.
        x = (-2., .5, 1.5)
        for q in (1., .2, .5):
            total = 0.
            for i,j,k in itertools.product(range(3),repeat=3):
                p1 = q/3 + (1-q)*((i+1)%3==j)
                p2 = q/3 + (1-q)*((j+1)%3==k)
                total += p1*p2*(x[i]+x[j]+x[k])**2/9
            self.assertAlmostEqual(total,s._variance(x,q))

    def test_invalid_variance(self):
        for v in (1.,math.nan):
            with self.assertRaises(ValueError):
                s._variance([v]*3,.2)

    def test_spa_threshold(self):
        threshold = -math.sqrt(2*math.log(math.log(s.N)))
        self.assertEqual(s._shift(threshold,s.N),0.)
        self.assertEqual(s._shift(threshold-.1,s.N),threshold-.1)
        self.assertEqual(s._shift(2.,s.N),0.)

    def test_rw_order_ties_and_cumulative_max(self):
        # Two hits on the first boundary, zero on the second, three on the last.
        self.assertEqual(s._stepdown([1,3,2],[[1,3,0],[1,4,0],[1,0,0]]),
                         [1.,.75,.75])
        self.assertEqual(s._stepdown([1,1],[[1,0],[0,0]]),[2/3,2/3])

    def test_shared_time(self):
        # Collinear columns must remain perfectly paired.
        with patch.object(s,'_fixture',lambda: ((i,2*i) for i in range(-108,108))):
            a=s.demo()
            x,y=a['stationary_se']
            self.assertAlmostEqual(2*x,y,delta=.000002)
            self.assertEqual(a['spa_consistent'],1.)

    def test_locked(self):
        a = s.demo()
        self.assertEqual(a,s.demo())
        self.assertTrue(a['synthetic'])
        self.assertEqual(a['state'],'LOCKED')
        self.assertEqual(a['spa_consistent'],1/(s.B+1))
        self.assertEqual(a['rw_basic'],[.117,1.,.0005])

import unittest
from forward_cohort import extend, DAY, BAR
from lab import COST


class Frozen(unittest.TestCase):
    def test_only_future(self):
        bars=[dict(time=i*BAR,open=100,close=100,low=99,high=101,volume=1) for i in range(288)]
        init=extend({},bars[:96],{},'abc',COST)
        self.assertEqual(init['start'],2*DAY)
        self.assertIs(extend(init,bars[:192],{},'abc',COST),init)
        with self.assertRaises(ValueError):
            extend(init,bars,{},'abc',COST)
        with self.assertRaises(ValueError):
            extend(init,bars,{},'def',COST)
        rates={i*BAR:0 for i in range(192,288,32)}
        result=extend(init,bars,rates,'abc',COST)
        self.assertEqual(len(result['accounts']),5)
        self.assertEqual(len(result['bars']),96)
        self.assertIs(extend(result,bars,rates,'abc',COST),result)

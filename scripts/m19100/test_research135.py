import unittest
from research135 import flags,episodes,score,DAY
from history import LOCK


class Gates(unittest.TestCase):
    def test_strict(self):
        before=[1,1,0,0,0]
        after=[1,1,1,0,0]
        self.assertEqual(flags(100,40,100,60,.01,2,1,before,after),(True,True,True))
        self.assertEqual(flags(100,50,100,60,0,2,2,after,after),(False,False,False))
        self.assertIsNone(flags(100,40,100,60,.01,None,1,before,after)[1])

    def test_cluster(self):
        labels={0:'bear',DAY:'bear',2*DAY:'bull',3*DAY:'bear'}
        self.assertEqual(episodes(labels),{0:0,DAY:0,2*DAY:2*DAY,3*DAY:3*DAY})
        with self.assertRaises(ValueError):
            episodes({LOCK:'bear'})

    def test_small_sample(self):
        t=1704067200000
        trades=[(t+1,2.)]
        audit=[dict(entry=t,side='long',pnl=2.)]
        result=score('test',7,'long',(trades,audit),trades,0,{t:t})
        self.assertIsNone(result['ex5'])
        self.assertIsNone(result['ex_best_episode'])
        self.assertFalse(result['passes'])

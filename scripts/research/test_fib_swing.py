import unittest
from fib_swing import open_trade, manage


class SwingExits(unittest.TestCase):
    def test_targets_on_separate_hours_then_trailing_stop(self):
        for side in (1,-1):
            arm = dict(balances=dict(compound=1200.,fixed=1200.),closed=0,trades=[])
            open_trade(arm,(side,100-9*side,100+10*side),100,0)
            pos = arm["position"]
            self.assertAlmostEqual(pos["risk"]*pos["sizes"]["compound"],6)
            self.assertAlmostEqual(pos["risk"]*pos["sizes"]["fixed"],5)
            for i,(start,end,trail) in enumerate([(4,11,None),(15,23,None),(18,13,100+side*15)]):
                o,c = 100+side*start,100+side*end
                manage(arm,(o,max(o,c),min(o,c),c),i,trail)
            self.assertEqual(arm["closed"],1)
            self.assertEqual([x["reason"] for x in pos["fills"]],["tp1","tp2","stop"])
            self.assertAlmostEqual(sum(x["fraction"] for x in pos["fills"]),1)

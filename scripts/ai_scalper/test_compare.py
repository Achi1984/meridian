import json,unittest
from compare import Race,restore,encode,levels
from maker_volume import VolumeMaker
from test_maker import batch,market,trade
from test_maker_volume import vol
import arm30, arm75, maker_volume

def tick(g):
    for e in g:
        for k,v in dict(executionReady=True,sellLow=None,buyHigh=None,bookMs=e['ts']*1000).items():
            e.setdefault(k,v)
    return g

class Comparison(unittest.TestCase):
    def test_levels(self):
        for ratio,passes in [(.29,0),(.30,1),(.49,1),(.50,2),(.74,2),(.75,3)]:
            h=[vol(batch(t),100 if t<=240 else 100*ratio)[0] for t in range(1,301)]
            for i,mod in enumerate((arm30,maker_volume,arm75)):
                self.assertEqual(mod.volume_gate(h,10)[0] is None,i<passes)
                self.assertIsNotNone(mod.volume_gate(h,1e9)[0])
                self.assertIsNotNone(mod.volume_gate(h[1:])[0])

    def test_accounts_and_restart(self):
        for low in (True,False):
            a=Race()
            ref=VolumeMaker()
            self.assertEqual(len(set(map(id,a.arms().values()))),4)
            self.assertTrue(all(x.cash==1000 for x in a.arms().values()))
            for t in range(1,306):
                if t<=300:
                    g=vol(batch(t),1 if not low else (10 if t<=240 else 0))
                elif t<=302:
                    g=market(t,volume=500 if low else 100)
                elif t==303:
                    g=trade(a.base,qty=2)
                else:
                    g=market(t,shift=1.4 if t==304 else 1.3)
                ref.observe(tick(g))
                a.step(t,g)
                if t in (298,302,303,304):
                    fresh=Race()
                    restore(fresh,json.loads(encode(a)))
                    a=fresh
                self.assertEqual(a.V3.cash,ref.volume.cash)
                self.assertEqual(a.base.depth_test.cash,ref.depth_test.cash)
            self.assertEqual(a.base.depth_test.trades,1)
            for x in (a.V3,a.V4,a.V5):
                self.assertEqual(x.trades,int(not low or x is a.V4))
                self.assertEqual(x.blocked_depth_closed,int(low and x is not a.V4))
            self.assertEqual(len(json.loads(encode(a.report()))['accounts']),4)

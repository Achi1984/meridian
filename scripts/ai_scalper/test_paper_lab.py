import unittest
from paper_lab import Lab,summary,maker_gate
from test_maker import batch,market,trade
from test_maker_volume import vol
from maker_volume import VolumeMaker
from sentinel import veto

class LabTest(unittest.TestCase):
    def prepared(self,q=True,d=1):
        memo={}
        x=Lab(q,False,memo)
        ref=VolumeMaker()
        for t in range(1,303):
            g=vol(batch(t),1) if t<=300 else market(t,d)
            memo.clear()
            x.observe(g)
            ref.observe(g)
        self.assertEqual(ref.summary(),x.summary())
        return x,memo

    def test_queue(self):
        for d in (1,-1):
            for q in (True,False):
                a,cache=self.prepared(q,d)
                key='sellLow' if d==1 else 'buyHigh'
                for t,size in enumerate([a.initial,.01],303):
                    cache.clear()
                    g=market(t,d)
                    g[0][key]=[a.order['price'],size]
                    g[0]['bookMs']=t*1000+1
                    a.observe(g)
                    self.assertEqual(a.extra,int(q and t==304))
                self.assertEqual(a.volume.filled,int(q))

    def test_missing_and_cross(self):
        x,cache=self.prepared()
        x.ahead=None
        g=market(303)
        g[0]['sellLow']=[x.order['price'],100]
        cache.clear()
        x.observe(g)
        self.assertEqual(x.filled,0)
        cache.clear()
        x.observe(trade(x,ts=304))
        self.assertEqual(x.filled,1)
        self.assertEqual(x.extra,0)

    def test_gate(self):
        a,_=self.prepared()
        h=[batch(t)[0] for t in range(1,301)]+[market(301,shift=.23)[0]]
        self.assertEqual(veto(h,1,a.bot),'Kosten')
        self.assertIsNone(maker_gate(h,1,a.bot))
        h[-1]['executionReady']=False
        self.assertEqual(maker_gate(h,1,a.bot),'Datenlücke')

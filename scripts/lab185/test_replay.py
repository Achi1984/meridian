import unittest
from replay import BAR, NOTIONAL, decisions, replay, summarize, trade, verdict


def bars(n):
    return [dict(time=i*BAR,open=100.,high=101.,low=99.,close=100.,volume=1.) for i in range(n)]


class Cases(unittest.TestCase):
    def test_missing_funding(self):
        import run
        from unittest.mock import patch
        def absent(*args):
            raise RuntimeError('unavailable') from run.HTTPError('url',404,'missing',{},None)
        with patch.object(run.src,'rows',side_effect=absent):
            self.assertIsNone(run.funding('BTCUSDT',0,BAR,{}))
        fill=trade('maker',1,99.5,bars(16),None)
        self.assertEqual(fill,('fill',None))
        with self.assertRaises(ValueError):
            summarize([dict(outcomes={'maker':fill})],'maker')

    def test_limit(self):
        b=bars(16)
        for side in (-1,1):
            b[0]=bars(1)[0]
            self.assertEqual(trade('maker',side,100,b,{})[0],'cross')
            b[0]['open']+=side*.1
            k='low' if side==1 else 'high'
            b[0][k]=100
            self.assertEqual(trade('maker',side,100,b,{})[0],'miss')
            b[0][k]=100-side*.01
            self.assertEqual(trade('deep',side,100,b,{})[0],'miss')
            _,t=trade('maker',side,100,b,{0:.1,BAR:.001})
            self.assertAlmostEqual(t['cost'],NOTIONAL*.001)
            self.assertAlmostEqual(t['funding'],-side*NOTIONAL*.001)
            b[0][k]=100-side*2
            _,t=trade('maker',side,100,b,{BAR:.001})
            self.assertEqual((t['end'],t['funding']),(0,0))
            self.assertAlmostEqual(t['gross'],-NOTIONAL*.015)

    def test_slots(self):
        b=bars(113)
        b[96].update(close=103,high=103,volume=3)
        f=dict(buy_share=.61,bid_share=.51,oi_change=.01)
        self.assertEqual(decisions(b[:97],f),dict(taker=-1,maker=-1,phase=1,deep=-1,cost=-1,strong=-1))
        self.assertFalse(decisions(b[:97],dict(f,bid_share=None)))
        self.assertNotIn('strong',decisions(b[:97],dict(f,buy_share=.56)))
        slots=replay(b,{}, {97*BAR:f},97*BAR,113*BAR)
        self.assertEqual(summarize(slots,'maker')['missed'],1)
        self.assertEqual(summarize(slots,'taker')['fills'],1)
        self.assertEqual(replay(b,{}, {},97*BAR,112*BAR),[])
        with self.assertRaises(ValueError):
            replay(b[:-1],{}, {},97*BAR,113*BAR)

    def test_cost_and_winners(self):
        b=bars(97)
        for row in b:
            row.update(high=100.01,low=99.99)
        b[-1].update(close=101,high=101,volume=3)
        self.assertNotIn('cost',decisions(b,dict(buy_share=.62,bid_share=.51,oi_change=.01)))
        trades=[dict(outcomes={'maker':('fill',dict(net=x,cost=1,gross=x+1,funding=0))})
                for x in (4,3,2,1,-2)]
        s=summarize(trades,'maker')
        self.assertEqual((s['net'],s['stress'],s['without3']),(8,3,-1))
        self.assertIn('Zu wenige',verdict(dict(maker=s,taker=s)))
        self.assertIn('verworfen',verdict(dict(maker=dict(s,fills=100,gross_bp=1),
                                              taker=dict(s,gross_bp=7))))

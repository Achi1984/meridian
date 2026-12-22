import unittest
import early as e
from book import assess


def bars(n):
    return [dict(time=i*e.BAR,high=101,low=99,open=100,close=100,volume=1) for i in range(n)]


class Cases(unittest.TestCase):
    def test_inside(self):
        b=bars(97)
        self.assertIsNone(e.signal(b))
        b[-1]['volume']=2
        self.assertEqual(e.signal(b),101)
        for key,x in [('high',102),('low',98),('close',99.9)]:
            self.assertIsNone(e.signal(b[:-1]+[dict(b[-1],**{key:x})]))

    def test_lag_and_charges(self):
        b=bars(113)
        b[96]['volume']=3
        t=97*e.BAR
        f={t:dict(buy_share=.55,oi_change=.001)}
        rates={t-e.BAR:.0001,t:.01,t+e.BAR:.002}
        s=e.evaluate('BTC',b,rates,f,t,t+16*e.BAR)
        self.assertEqual(len(s),1)
        r=s[0]['trades']['flow']
        self.assertAlmostEqual(r['funding'],-.002*e.NOTIONAL)
        self.assertAlmostEqual(r['net'],-.0036*e.NOTIONAL)
        self.assertEqual(e.summary(s,'flow')['without3'],r['net'])
        for field,x in [('oi_change',None),('oi_change',0),('buy_share',.54)]:
            self.assertFalse(e.confirm(dict(f[t],**{field:x}),0))
        self.assertFalse(e.confirm(f[t],.00011))

    def test_next_bar_trail_and_gap(self):
        b=bars(16)
        b[0].update(high=104,close=103)
        b[1].update(open=99,low=98)
        t=e.long_trade(b,{},True)
        self.assertEqual((t['end'],t['exit'],t['reason']),(e.BAR,99,'trail'))
        b[0]['low']=98
        self.assertEqual(e.long_trade(b,{},True)['exit'],98.5)

    def test_book(self):
        sell=dict(T=1,m=True,p='100',q='2')
        ticks=[sell, dict(sell,T=0),dict(sell,T=10001),dict(sell,m=False)]
        self.assertFalse(assess(100,2,1,0,ticks)['queue_covered'])
        ticks.extend([dict(sell,T=10000),dict(sell,p='99')])
        self.assertEqual(assess(100,2,1,0,ticks),dict(sold=4,through=True,queue_covered=True))

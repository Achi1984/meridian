from unittest import TestCase

from sim102 import BAR,FEE,MAKER,DEPTH,preprocess,simulate


def one():
    bars=[dict(time=k*BAR,open=100.,close=100.,high=100.,low=100.,volume=1.)
          for k in range(132)]
    bars[96].update(open=101.,high=103.,volume=2.)
    return dict(bars=bars,rates={},gaps=[])


class Portfolio(TestCase):
    def setUp(self):
        self.data={'ENA':one()}
        self.limit=100*(1-DEPTH)

    def replay(self,execution='taker',threshold=None,end=132):
        return simulate(preprocess(self.data),97,end,self.data,threshold,execution)

    def test_settlement_and_cost(self):
        self.data['ENA']['rates']={97*BAR:.01,129*BAR:.001,130*BAR:.02}
        x=self.replay()
        self.assertEqual((x['n'],x['open'],x['funding']),(1,0,1.))
        self.assertAlmostEqual(x['net'],-2.4)
        self.assertAlmostEqual(x['stress'],-3.8)
        self.assertAlmostEqual(x['net'],x['realized'])
        self.assertAlmostEqual(self.replay(end=129)['net'],-1.4)

    def test_maker_paths(self):
        candle=self.data['ENA']['bars'][97]
        candle.update(low=self.limit)
        self.assertEqual(self.replay('maker')['unreached'],1)
        candle.update(low=self.limit-.02)
        x=self.replay('maker')
        proceeds=1000*100/self.limit
        self.assertAlmostEqual(x['net'],proceeds*(1-FEE)-1000*(1+MAKER))
        self.assertEqual(self.replay('queue')['queue_miss'],1)
        candle.update(low=99.)
        self.assertEqual(self.replay('queue')['fills'],1)
        candle.update(open=self.limit)
        self.assertEqual(self.replay('maker')['marketable'],1)

    def test_reserve_before_low(self):
        self.data={c:one() for c in 'ABCDEF'}
        self.data['F']['bars'][97].update(low=98.)
        x=self.replay('maker')
        self.assertEqual((x['orders'],x['cash_blocked'],x['nonfills'],x['fills']),(5,1,5,0))
        y=self.replay()
        self.assertAlmostEqual(y['cost'],5000/(1+FEE)*2*FEE)
        self.assertEqual(y['fills'],5)

    def test_correlation(self):
        self.data['TWO']=one()
        for a in self.data.values():
            a['bars'][82]['close']=101.
            a['bars'][82]['high']=101.
        self.assertEqual(self.replay(threshold=.85)['corr_blocked'],1)
        self.assertEqual(self.replay()['orders'],2)

    def test_exclusion(self):
        self.data['ENA']['gaps']=[129*BAR]
        self.assertEqual(self.replay()['excluded'],1)
        self.assertEqual(self.replay(end=129)['fills'],1)
        self.data['ENA']['gaps']=[97*BAR]
        self.assertEqual(self.replay()['fills'],1)

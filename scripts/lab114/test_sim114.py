from collections import defaultdict
from unittest import TestCase
import replay108
from sim114 import BAR, FEE, MAKER, prepare, correlations, simulate, distance


def item():
    bars=[dict(time=k*BAR, open=100., close=100., high=100., low=100., volume=1., quote=200000.)
          for k in range(225)]
    bars[96].update(open=101.,high=103.,volume=2.)
    bars[97].update(low=99.9,high=100.1)
    return dict(bars=bars,rates={97*BAR:.01,129*BAR:.001,130*BAR:.02},gaps=[])


class Sim(TestCase):
    def setUp(self):
        self.row=item()

    def run_model(self,execution='taker',side='long',risk='fixed',end=132,causal=False):
        signals=defaultdict(list)
        data={'A':prepare('A',self.row,signals,0)}
        self.ledger=[]
        return simulate(data,signals,correlations(data),97,end,execution,side,risk,self.ledger,causal)

    def test_exact_long_replay(self):
        self.row['bars'][129].update(open=104.,high=104.)
        for execution in ('maker','taker','queue'):
            for end in (128,132):
                signals=defaultdict(list)
                data={'A':replay108.prepare('A',self.row,signals,0)}
                ref=replay108.simulate(data,signals,correlations(data),97,end,execution,True,False)
                r=self.run_model(execution,end=end)
                for k in r.keys() & ref.keys():
                    self.assertAlmostEqual(ref[k],r[k])

    def test_reverse_taker_funding_and_cost(self):
        self.row['bars'][129].update(open=95.,low=95.)
        long=self.run_model()
        short=self.run_model(side='short')
        self.assertAlmostEqual(short['funding'],-.95)
        self.assertAlmostEqual(short['cost'],1950*FEE)
        self.assertAlmostEqual(short['net'],50+.95-1950*FEE)
        self.assertAlmostEqual(short['stress'],short['net']-short['cost'])
        self.assertAlmostEqual(short['net']+long['net'],-2*1950*FEE)

    def test_reverse_maker_and_mark(self):
        r=self.run_model('maker','short',end=98)
        t=self.ledger[0]
        self.assertEqual(t['reason'],'open')
        self.assertAlmostEqual(t['entry'],100.05)
        self.assertAlmostEqual(r['cost'],1000*MAKER+1000/1.0005*FEE)
        self.row['bars'][97].update(high=100.)
        self.assertEqual(self.run_model('maker','short')['unreached'],1)
        self.row['bars'][97].update(open=101.,high=101.)
        self.assertEqual(self.run_model('maker','short')['marketable'],1)

    def test_risk_budget_on_fill_bar(self):
        self.row['bars'][95].update(high=130.)
        self.row['bars'][97].update(high=155.,low=45.)
        for side in ('long','short'):
            s=self.run_model('maker',side,'adaptive')
            self.assertEqual(s['stops'],1)
            self.assertAlmostEqual(s['net'],-25.)
            self.assertEqual(self.ledger[0]['exit_i'],97)
            self.assertLess(self.ledger[0]['amount'],1000.)

    def test_gap_stop_and_daily_halt(self):
        self.row['bars'][98].update(open=80.,low=70.)
        r=self.run_model(risk='wall')
        self.assertEqual(self.ledger[0]['exit'],80.)
        self.assertEqual(r['daily_halts'],1)
        self.assertEqual(r['halted'],0)
        self.row['bars'][98].update(open=10.,low=10.)
        self.assertEqual(self.run_model(risk='wall')['halted'],1)
        self.row['bars'][98].update(open=150.,high=160.)
        s=self.run_model(side='short',risk='adaptive')
        self.assertEqual(self.ledger[0]['exit'],150.)
        self.assertAlmostEqual(s['net'],-500-2500*FEE)

    def test_causal_gaps(self):
        self.row['gaps']=[99*BAR]
        self.assertEqual(self.run_model()['excluded'],1)
        r=self.run_model(causal=True)
        self.assertEqual(r['gap_exits'],1)
        self.assertEqual(self.ledger[0]['exit_i'],98)
        self.assertAlmostEqual(r['net'],-2000*FEE)

    def test_atr_uses_only_previous_bars(self):
        def dist():
            return distance(prepare('A',self.row,defaultdict(list),0),97)
        self.assertEqual(dist(),.01)
        self.row['bars'][97]['high']=200.
        self.assertEqual(dist(),.01)
        self.row['bars'][95]['high']=200.
        self.assertEqual(dist(),.08)

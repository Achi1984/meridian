import unittest
from nightly import BAR,DAY,simulate,study,render


class TestNightly(unittest.TestCase):
    def test_idle(self):
        bars=[dict(time=t,open=100,high=100,low=100,close=100,volume=1) for t in range(0,56*DAY,BAR)]
        rates={t:0. for t in range(0,56*DAY,32*BAR)}
        data={c:(bars,rates) for c in ('BTC','ETH','SOL','BINANCE')}
        doc,rows=study(data,56*DAY)
        self.assertEqual(rows,[])
        self.assertTrue(all(not v['qualified'] for v in doc['results'].values()))
        self.assertIn('keine Variante',render(dict(doc,created=57*DAY,run=123)))

    def test_costs_gap_and_funding(self):
        bars=[dict(time=t,open=p,high=p,low=p,close=p) for t,p in [(0,100),(BAR,95)]]
        trades,curve=simulate('BTC',bars,{0:.01,BAR:.001},{0:1,BAR:-1},0,2*BAR,1000)
        self.assertEqual(len(trades),1)
        self.assertEqual(trades[0]['reason'],'stop')
        self.assertAlmostEqual(curve[-1],2.5*(-5-.095-.0008*195))

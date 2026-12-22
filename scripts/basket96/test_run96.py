import tempfile
from pathlib import Path
from unittest import TestCase
from run96 import START, DAY, BAR, algo_engine, portfolio, check
from engine96 import seed
from ranking96 import ranking
from test_watch import fake


def initial():
    return dict(seed(START),version='V12.92',role='paper')


class Accounts(TestCase):
    def test_isolation(self):
        import runner480
        algo=algo_engine()
        self.assertNotIn('ALGO',runner480.VERSIONS)
        self.assertEqual(algo.VERSIONS,{'ALGO':'V12.91'})
        self.assertEqual(algo.START,START)
        check(initial())
        for fields in [dict(live=True),dict(initial=1000),dict(mode='adaptive'),dict(minutes=240)]:
            with self.assertRaises(ValueError):
                check(dict(initial(),**fields))

    def test_snapshot(self):
        def load(market,first,end):
            b=[dict(time=t,open=1,high=1,low=1,close=1,volume=1) for t in range(first,end,BAR)]
            return b,{t:0 for t in range(first,end,32*BAR)},1,8
        s,events=portfolio(initial(),START+BAR,load)
        self.assertEqual(portfolio(s,START+BAR,load),(s,[]))
        self.assertEqual(s['equity'],5000)
        self.assertEqual(len(s['comparisons']),4)
        s['comparisons']['corr']['mode']='btc'
        new,_=portfolio(s,START+2*BAR,load)
        self.assertIn('error',new['comparisons']['corr'])
        self.assertEqual(new['equity'],5000)
        with self.assertRaises(ValueError):
            portfolio(s,START+2*BAR,lambda *a:(load(*a)[0],{},1,8))

    def test_rank(self):
        def api(endpoint):
            if endpoint.startswith('actions/'):
                return fake(endpoint)
            if 'portfolio-5000' in endpoint:
                return dict(initial(),observed_until=START)
            if 'algo-480' in endpoint:
                s=dict(fake('contents/state.json?ref=v12-icp-480'),market='ALGO-USDT-SWAP',start=START,version='V12.91')
            else:
                s=fake(endpoint)
            s.update(next=START+BAR,observed_until=START+BAR)
            if 'algo-120' in endpoint:
                s.update(closed=1,equity=1001,net=1)
            return s
        with tempfile.TemporaryDirectory() as d:
            page,alerts=ranking(Path(d),START+BAR,api)
            self.assertFalse(alerts)
            self.assertIn('1. algo-120 · +1.00',page)
            self.assertIn('Equity 5000.00',page)
            self.assertIn('9 Paperbots und 5 Vorwärtstests',page)

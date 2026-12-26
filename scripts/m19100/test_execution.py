import copy,unittest
from execution import depth,minutes,compare,plan,collect,M,Q,NAMES,LOCK
from unittest.mock import patch
T=1798315200000
def sample():
    s={T+i*M:dict(bars=dict(opens=[1.0]*7,close=1.1,previous=1),oi=120,rate=.001) for i in range(0,481,15)}
    s[T]['oi']=100
    s[T+300*M]['bars']['close']=.99
    return s
def ledger():
    return dict(last=T+487*M,signals=[dict(t=T,**{n:'filled' for n in NAMES})],
        accounts={n:dict(trades=[]) for n in NAMES})
class Test(unittest.TestCase):
    def test_decisions(self):
        for n,k in zip(NAMES,[240,480,300]):
            self.assertEqual(plan(n,T,sample(),T+480*M),(1.,1.,-.001,T+k*M))
            self.assertIsNone(plan(n,T,sample(),T+239*M))
    def test_equal_oi(self):
        s=sample();s[T]['oi']=120
        self.assertEqual(plan('OI',T,s,T+480*M)[-1],T+240*M)
    def test_cost(self):
        st=ledger()
        p=dict(signal=T,entry=T+5*M+3,exit=T+241*M,ask=1.01,bid=.99,fees=1.26,
               funding=-.9,qty=900,net=-20.16,due=240)
        st['accounts']['Control']['trades']=[p]
        a=compare(st,sample(),st['last'])
        self.assertAlmostEqual(a['Control']['delta_usdt'],-17.76)
        self.assertEqual(a['OI']['rows'][0]['status'],'pending_paper')
        self.assertIsNone(a['OI']['delta_usdt'])
        p['net']=0
        with self.assertRaises(ValueError):compare(st,sample(),st['last'])
    def test_missing(self):
        st=ledger()
        r=compare(st,{},st['last'])
        self.assertEqual(r['Adaptive']['rows'][0]['status'],'missing_reference')
        self.assertIsNone(r['Control']['delta_usdt'])
    def test_zero_volume(self):
        s=sample()
        s[T+240*M]['bars']['opens'][0]=None
        with self.assertRaises(TypeError):plan('Control',T,s,T+480*M)
    def test_keys_and_lock(self):
        st=ledger();st['signals']*=2
        with self.assertRaises(ValueError):compare(st,sample(),st['last'])
        with self.assertRaises(ValueError):compare(ledger(),sample(),LOCK)
        with patch('execution.clock',return_value=LOCK),patch('execution.feeds.request') as f:
            with self.assertRaises(ValueError):collect(LOCK)
            f.assert_not_called()
    def test_depth(self):
        d=depth(dict(quote_ms=T,spread_bps=1,ask=1,bid=.9999,asks=[(1,10),(1.01,1000)],bids=[(.9999,20)]))
        self.assertIsNone(d['sell']['vwap'])
        self.assertEqual(d['buy']['target_qty'],990)
        self.assertAlmostEqual(d['buy']['vwap'],(10+980*1.01)/990)
    def test_candles(self):
        bars=[[T+i*M,1,1,1,1,1,0,0,'1'] for i in range(-31,7)]
        self.assertEqual(minutes(bars,T,T+7*M)['opens'],[1]*7)
        bars[-1][-1]='0'
        with self.assertRaises(KeyError):minutes(bars,T,T+7*M)

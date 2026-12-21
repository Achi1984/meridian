import unittest
from copy import deepcopy
from observe import observe, funding, BAR, HOUR, HOLD, PROXY, COINS

T = 20808*24*HOUR
COIN = 'ONDO'


class Fake:
    def __init__(self):
        self.t=T+30000
        self.quantity=110
        self.lag=0
        self.gap=False
        self.tick_size=.01
        self.failure=False

    def now(self):
        return self.t

    def pause(self,seconds):
        self.t += round(1000*seconds)

    def instruments(self):
        return [] if self.failure else COINS

    def bars(self,c,end,count):
        bars=[dict(time=end-i*BAR, low=98, open=98, close=98.5,
                   high=99, volume=2000, quote=200000) for i in range(count,0,-1)]
        if c in ('ONDO','SKY') and end==T:
            bars[-1].update(open=101,high=102,close=100.1,volume=4000,
                            quote=200000 if c=='ONDO' else 50000)
        return bars

    def _contract(self,c):
        return dict(instId=c+'-USDT-SWAP',ctVal=1,tick=self.tick_size,lot=1,minimum=1)

    def tick(self,c): return .01
    def lot(self,c): return 1
    def minimum(self,c): return 1

    def book(self,c):
        return dict(instId=c+'-USDT-SWAP',ctVal=1,time=self.t,T=self.t-self.lag,
                    seqId=self.t,bids=[[100.,100]],asks=[[100.01,100]])

    def trades(self,c,start,end):
        return [dict(a=3,p=100,q=self.quantity,m=True,T=start+10)]

    def _get(self,path,instId,limit):
        return [dict(instId=instId, fundingTime=T+i*HOUR, realizedRate='.001')
                for i in (12,8,4,0) if T+i*HOUR<=self.t and not (self.gap and i==4)]

    def funding(self,c,start,end):
        return [dict(fundingTime=T+i*HOUR, fundingRate=.001,markPrice=100.) for i in (4,8)]


class TestObserver(unittest.TestCase):
    def setUp(self):
        self.feed=Fake()
        self.state=None

    def run_at(self,t):
        self.feed.t=t
        before=deepcopy(self.state)
        state, self.raw=observe(self.state,self.feed,self.feed.pause)
        self.assertEqual(self.state,before)
        self.state=state
        return state['rows'][0]

    def test_paired_costs_and_proxy(self):
        self.assertEqual(self.run_at(T+30000)['status'],'waiting_tape')
        self.assertEqual(self.state['rows'][1]['reason'],'volume')
        self.assertIsNone(self.state['rows'][1]['net_usdt'])
        self.run_at(T+35000)
        self.assertEqual(len(self.state['rows']),2)
        r=self.run_at(T+BAR+30000)
        self.assertEqual(r['status'],'waiting_exit')
        self.assertIsNone(r['net_usdt'])
        r=self.run_at(T+HOLD-30000)
        self.assertIn('exit_book',r)
        self.assertIsNone(r['net_usdt'])
        r=self.run_at(T+12*HOUR+30000)
        self.assertEqual(r['status'],'closed_modeled')
        self.assertEqual(r['funding_mark'],PROXY)
        self.assertAlmostEqual(r['net_usdt'],-.9-2.0)
        self.assertAlmostEqual(r['stress_usdt'],-1.8-2.0)
        self.assertEqual(self.raw['settlements'][0]['packet']['entry_tape']['trades'][0]['q'],110)

    def test_no_fill(self):
        self.feed.quantity=99
        self.run_at(T+30000)
        r=self.run_at(T+BAR+30000)
        self.assertEqual((r['status'],r['net_usdt']),('no_fill',0))

    def test_missed_exit(self):
        self.run_at(T+30000)
        self.run_at(T+BAR+30000)
        r=self.run_at(T+HOLD+31000)
        self.assertEqual(r['status'],'filled_unvalued')
        self.assertIsNone(r['net_usdt'])
        self.assertGreater(self.state['missed'],0)

    def test_stale_placement(self):
        self.feed.lag=1500
        r=self.run_at(T+30000)
        self.assertEqual(r['status'],'unknown')
        self.assertIsNone(r['net_usdt'])

    def test_tape_changed(self):
        self.run_at(T+30000)
        self.run_at(T+BAR+30000)
        self.run_at(T+HOLD+1000)
        self.feed.quantity=112
        r=self.run_at(T+12*HOUR+30000)
        self.assertEqual(r['detail'],'entry tape changed')
        self.assertIsNone(r['net_usdt'])

    def test_contract_reversion_is_terminal(self):
        for delay in (35000, 2*BAR, HOLD+1000, HOLD+BAR):
            with self.subTest(delay=delay):
                self.setUp()
                self.run_at(T+30000)
                if delay>BAR:
                    self.run_at(T+BAR+30000)
                if delay>HOLD+1000:
                    self.run_at(T+HOLD+1000)
                self.feed.tick_size=.02
                r=self.run_at(T+delay)
                self.assertEqual(r['detail'],'contract changed')
                self.assertNotIn('decision',r)
                self.assertFalse(self.raw['exits'])
                self.feed.tick_size=.01
                self.run_at(T+HOLD+2*BAR)
                r=self.run_at(T+12*HOUR+30000)
                self.assertEqual(r['detail'],'contract changed')
                self.assertIsNone(r['net_usdt'])

    def test_saved_exit_on_panel_failure(self):
        self.run_at(T+30000)
        self.run_at(T+BAR+30000)
        self.feed.failure=True
        row=self.run_at(T+HOLD+1000)
        self.assertIn('exit_book',row)
        self.assertIn('panel_error',self.state)
        self.assertEqual(self.state['observed_until'],T+BAR)
        self.assertEqual(self.state['engine']['observed_until'],T+BAR)
        self.feed.failure=False
        row=self.run_at(T+12*HOUR+30000)
        self.assertNotIn('panel_error',self.state)
        self.assertEqual(row['status'],'closed_modeled')
        self.assertEqual(row['exit_ms'],T+HOLD+1000)
        self.assertEqual(row['exit_notional_usdt'],1000.)

    def test_gap(self):
        self.feed.gap=True
        self.feed.t=T+13*HOUR
        with self.assertRaises(ValueError):
            funding(self.feed,COIN,T+35000,T+HOLD+1000)

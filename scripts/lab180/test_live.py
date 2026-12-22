import unittest
from live import conditions,cascade,MIN
from study import simulate,confirmed,BAR
from nightly import simulate as baseline

class Live(unittest.TestCase):
    def test_vote(self):
        a=dict(status='ok',events=[dict(symbol='BTC-USDT-SWAP',side='sell',ts=t) for t in (1,1,3)])
        b=dict(status='empty',events=[])
        self.assertEqual(cascade('BTC',a,b),1)
        self.assertEqual(cascade('ETH',a,b),0)
        b=dict(status='ok',events=[dict(symbol='BTCUSDT',position='short',ts=t) for t in (1,2)])
        self.assertEqual(cascade('BTC',a,b),0)

    def test_freshness(self):
        a=dict(status='ok',oi_ts=0,oi_contracts=100)
        b=dict(status='ok',oi_ts=15*MIN,oi_contracts=101,buy_fraction=.60,bid_fraction=.53)
        self.assertTrue(conditions(a,b)[1])
        self.assertFalse(conditions(a,b,True)[1])
        b['oi_ts']=40*MIN
        self.assertFalse(conditions(a,b)[1])

    def test_exit(self):
        bars=[dict(time=i*BAR,open=100+i,high=101+i,low=100+i,close=101+i) for i in range(16)]
        args=('BTC',bars,{}, {0:1},0,16*BAR,1000.)
        obs={b['time']:dict(bid_share=.51,buy_share=.6,oi_change=.02) for b in bars}
        self.assertTrue(confirmed(obs[0],1))
        self.assertEqual(simulate(*args,obs),baseline(*args))
        obs[BAR]=dict(bid_share=.4,buy_share=.4,oi_change=.01)
        result=simulate(*args,obs)[0][0]
        self.assertEqual((result['price'],result['reason']),(101,'flow'))

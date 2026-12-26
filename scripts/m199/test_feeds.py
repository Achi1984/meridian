import unittest
from unittest.mock import patch
import feeds as f

T=1798311600000
M,Q=f.M,f.Q

def fixtures():
    bars=[[T-j*Q,100,101,99,100,20,None,None,'1'] for j in range(1,98)]
    bars[0][1:6]=[103,104,101,102,30]
    bars.insert(0,[T,1,1,1,1,1000,None,None,'0'])
    return dict(
        meta=[dict(instId=f.ID,ctType='linear',state='live',ctValCcy='ALGO',
                   settleCcy='USDT',ctMult=1,lotSz=1,minSz=1,ctVal='10')],
        book=[dict(ts=T,bids=[[100,2],[99,5]],asks=[[101,3],[102,1]])],
        bars=bars,spot=[[T-Q,0,0,0,0,2,T-1,0,0,1]],
        perp=[[T-Q,0,0,0,0,2,T-1,0,0,1.1]],
        oi=[dict(symbol='ALGOUSDT',timestamp=T-5*M*j,sumOpenInterest='100') for j in range(1,109)],
        funding=[dict(instId=f.ID,fundingTime=T-i*480*M,realizedRate='0.0001') for i in range(4)])

class TestFeeds(unittest.TestCase):
    def setUp(self):
        self.data=fixtures()
    def snap(self,strict=True):
        with patch.object(f,'clock',return_value=T+1000),patch.object(f,'request',side_effect=self.data.__getitem__):
            return f.snapshot(strict)
    def test_signal(self):
        x=self.snap()
        self.assertTrue(x['signal'])
        self.assertEqual(max(x['closes']),T)
        self.assertEqual(x['closes'][T],102)
        self.assertEqual(x['ask_qty'],30)
        self.assertEqual(x['bids'][1],(99,50))
        self.data['perp'][0][9]=1
        self.assertFalse(self.snap()['signal'])
    def test_candles(self):
        self.data['bars'][1][8]='0'
        with self.assertRaises(ValueError):self.snap()
    def test_crossed_or_stale(self):
        self.data['book'][0]['ts']=T-10000
        with self.assertRaises(ValueError):self.snap(False)
        self.data['book'][0]['ts']=T
        self.data['book'][0]['bids'][0]=[101,1]
        with self.assertRaises(ValueError):self.snap()
    def test_gap(self):
        self.data['oi'].pop(80)
        with self.assertRaises(ValueError):self.snap()
        self.data.pop('spot')
        x=self.snap(False)
        self.assertEqual(x['oi'],{})
        self.assertFalse(x['signal'])
        self.assertEqual(x['errors'],['spot','oi'])
    def test_funding(self):
        del self.data['funding'][1]
        with self.assertRaises(ValueError):self.snap(False)
    def test_grids(self):
        self.data['perp'][0][6]=T
        with self.assertRaises(ValueError):self.snap()
        self.data['perp'][0][6]=T-1
        self.data['perp'][0][9]=float('nan')
        with self.assertRaises(ValueError):self.snap()
    def test_stop(self):
        with patch.object(f.time,'time_ns',return_value=f.LOCK*1_000_000),patch.object(f,'urlopen') as get:
            with self.assertRaises(ValueError):f.snapshot()
            get.assert_not_called()
        with patch.object(f.time,'time_ns',return_value=(f.LOCK-20000)*1_000_000),patch.object(f,'urlopen') as get:
            with self.assertRaises(ValueError):f.request('spot')
            get.assert_not_called()

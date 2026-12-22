import unittest
from unittest.mock import patch
import depth as d


T=1704067200000


class DepthTest(unittest.TestCase):
    def test_book_age_and_static_side(self):
        def sample(frozen=False):
            records={}
            for i in range(30):
                records[T+i*30000,-1]=(10+i,99*(10+i))
                records[T+i*30000,1]=(10,1010) if frozen else (10+i,101*(10+i))
            return records
        self.assertEqual(d.bids(sample()),{T+d.BAR:.495})
        self.assertFalse(d.bids(sample(True)))
        rows=sample()
        del rows[T+870000,1],rows[T+840000,1],rows[T+810000,1]
        self.assertFalse(d.bids(rows))

    def test_inputs(self):
        self.assertEqual(d.stamp('2024-01-01 00:00:00'),T)
        o=d.parse('metrics','BTCUSDT',T,[['create_time'],['2024-01-01 00:00:00','BTCUSDT',10]])
        self.assertEqual(o,{T:10})
        row=[str(T),1,2,.5,1,100,str(T+d.BAR-1),0,1,78]
        self.assertEqual(d.parse('15m','BTCUSDT',T,[row]),{T:.78})
        row[-1]=105
        self.assertRaises(ValueError,d.parse,'15m','BTCUSDT',T,[row])
        with patch.object(d,'fetch',side_effect=[b'bad',b'archive']):
            self.assertRaises(ValueError,list,d.archive('x',{}))

    def test_no_future_or_invented_depth(self):
        def fixture(task):
            _,kind,day=task
            rows={'15m':{T:.25,T+d.BAR:.9},
                  'metrics':{T-d.STEP:100,T+2*d.STEP:110,T+3*d.STEP:20}}
            return kind,rows.get(kind,{}) if day==T else {},{},{}
        with patch.object(d,'part',side_effect=fixture):
            panel,receipt=d.load('BTC',T+d.BAR,T+2*d.BAR)
        result=panel[T+d.BAR]
        self.assertIsNone(result['bid_share'])
        self.assertAlmostEqual(result['oi_change'],.1)
        self.assertEqual(result['buy_share'],.25)
        self.assertEqual(receipt['coverage']['bid_share'],0)

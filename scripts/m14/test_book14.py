import unittest
from book14 import D,CUT,analyze,sweep,levels

class BookTest(unittest.TestCase):
    def setUp(self):
        self.ok=dict(instId='ABC-USDT-SWAP',state='live',ctType='linear',settleCcy='USDT',
                     ctValCcy='ABC',ctVal='10',ctMult='1',lotSz='1',minSz='1',maxMktSz='100')
        self.bn=dict(status='TRADING',contractType='PERPETUAL',quoteAsset='USDT',
                     filters=[dict(filterType='MARKET_LOT_SIZE',stepSize='1',minQty='1',maxQty='50'),
                              dict(filterType='MIN_NOTIONAL',notional='5')])
        self.book={'bids':[['1','1'],['0.99','30']], 'asks':[['1.01','25']], 'T':1000, 'ts':'1000'}

    def test_contract(self):
        r=analyze('OKX',self.ok,self.book,1001)
        self.assertEqual(r['sell_qty'],2)
        self.assertEqual(r['sell_value'],D('19.9'))
        self.assertEqual(r['sell_vwap'],D('.995'))
        self.assertEqual(r['buy_levels'],1)
        self.assertIsNone(r['min_value'])

    def test_filters(self):
        r=analyze('Binance',self.bn,self.book,1001)
        self.assertEqual(r['sell_qty'],25)
        self.assertEqual(r['buy_qty'],24)
        self.assertEqual(r['sell'],'modeled')
        self.bn['filters'][1]['notional']='25'
        self.assertEqual(analyze('Binance',self.bn,self.book,1001)['sell'],'below_min')
        self.ok['ctVal']='26'
        self.assertEqual(analyze('OKX',self.ok,self.book,1001)['buy'],'size')

    def test_fail_closed(self):
        self.book['asks']=[['1.01','1']]
        self.assertEqual(analyze('Binance',self.bn,self.book,1001)['buy'],'insufficient')
        self.book['asks']=[['1','1']]
        with self.assertRaises(ValueError): analyze('Binance',self.bn,self.book,1001)
        with self.assertRaises(ValueError): levels([['1','1'],['1','2']],1)
        with self.assertRaises(ValueError): levels([['1','NaN']],1)
        self.assertIsNone(sweep(levels([(i,1) for i in range(1,22)],1),D(21)))

    def test_time(self):
        for t in (999,61001,CUT):
            with self.assertRaises(ValueError): analyze('Binance',self.bn,self.book,t)
        self.book['T']=CUT
        with self.assertRaises(ValueError): analyze('Binance',self.bn,self.book,CUT+1)

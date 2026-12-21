import unittest
from alerts132 import dominance,enrich,DAY

class Alerts(unittest.TestCase):
    def test_backup(self):
        def read(url,parse):
            if 'coingecko' in url: return (55,0)
            return parse({'bitcoin_dominance_percentage':53,'last_updated':172799})
        self.assertEqual(dominance(2*DAY,read)['provider'],'CoinPaprika')
        self.assertIsNone(dominance(4*DAY,read)['global_share'])
    def test_edges(self):
        b=dict(btc30=-1,ethbtc30=1,breadth7=10,beat_btc90=50,count=25,day=10*DAY,watch=True)
        a=enrich(b,{})
        self.assertEqual(a['passed'],4)
        self.assertEqual(enrich(dict(b,day=11*DAY),a)['since'],10*DAY)
        self.assertIsNone(enrich(dict(b,breadth7=None,watch=False),a)['since'])
        with self.assertRaises(ValueError): enrich(dict(b,btc30=0),a)

import unittest
from types import SimpleNamespace
from liquidity90 import diagnose


class DepthTest(unittest.TestCase):
    def setUp(self):
        self.r = SimpleNamespace(venue='OKX',coin='X',day='2025-01-01',minute=10,
                                 kind='exit',units=2,step=1,price=2.5,prior=500)
        self.key = 'X',self.r.day,10

    def test_strict_limits(self):
        a,b = diagnose(self.r,{(*self.key,0):[(2,1),(3,1)],(*self.key,5000):[(2,1)]},{})
        self.assertEqual((a['below5'],a['turnover'],a['levels'],a['vwap']),(False,'within',2,2.5))
        self.assertEqual(b['status'],'shortage')

    def test_entry_not_ask(self):
        self.r.kind='entry'
        self.r.prior=0
        a, = diagnose(self.r,{(*self.key,0):[(2,3)]},{})
        self.assertEqual((a['turnover'],a['status']),('over','missing'))

    def test_band(self):
        self.r.venue='Binance'
        self.r.prior=None
        for age,expected in [(0,'missing'),(301,'missing'),(300,'exceeds')]:
            a, = diagnose(self.r,{}, {self.key:SimpleNamespace(age_sec=age,ask1=4)})
            self.assertEqual((a['turnover'],a['status']),('missing',expected))

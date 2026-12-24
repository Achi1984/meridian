import unittest
from replay50 import monday,trend,Ledger,datetime,timezone


class Timing(unittest.TestCase):
    def test_sunday_close(self):
        start=int(datetime(2024,1,7,tzinfo=timezone.utc).timestamp()*1000)
        prices={'BTC':100,'ALT':100}
        out={}
        b={k:[(0,0,0,101)]*96+[(0,0,0,1)]*96 for k in prices}
        monday(start,b,prices,out)
        self.assertEqual(out['2024-02']['phase'],'green')
        self.assertEqual(prices['BTC'],101)

    def test_trend_entry_after_close(self):
        b=[(10,10,10,10,0)]*160
        b[96]=(10,12,10,11,0)
        self.assertEqual(set(trend(b)),{('ema',97),('breakout',97)})
        b[97]=(1,50,1,44,0)
        self.assertEqual(set(trend(b)),{('ema',97),('breakout',97)})

    def test_fees_and_funding(self):
        a=Ledger(7)
        b={'C':[(10,10,10,10,1)]*120}
        for i in range(97,114):
            a.track(1672531200000,i,b,{'C':{100:.001}}, {'C':True} if i==97 else {})
        self.assertEqual(len(a.closed),1)
        self.assertAlmostEqual(a.closed[0],-2.4)

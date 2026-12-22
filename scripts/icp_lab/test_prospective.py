import unittest
from prospective import collect, FIRST, START, BAR


class Forward(unittest.TestCase):
    def load(self,symbol,start,end):
        return ([dict(time=t,open=100,close=100,volume=1,high=100,low=100)
                 for t in range(start,end,BAR)],dict.fromkeys(range(start,end,32*BAR),0.),1,8)

    def test_isolated(self):
        old=collect(self.load,None,START+BAR)
        self.assertEqual(len(old['results']['ICP']),48)
        self.assertEqual(collect(self.load,old,START+BAR),old)
        self.assertEqual(collect(self.load,old,START+2*BAR)['until'],START+2*BAR)
        old['hashes']['BTC']='corrupt'
        with self.assertRaises(ValueError):
            collect(self.load,old,START+2*BAR)

    def test_no_history(self):
        self.assertIsNone(collect(self.load,None,START-BAR))
        self.assertFalse(collect(self.load,None,START)['results']['ALGO']['down_60_plain']['n'])

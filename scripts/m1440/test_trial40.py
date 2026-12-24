import unittest
from data40 import rows
from trial40 import flags,Desk,PAPER

class TestTrial(unittest.TestCase):
    def test_exact_lags(self):
        bars=[(1,1,1,1)]*99
        for lag in range(6):
            row=flags(97,{97-lag},bars)
            self.assertEqual(row['prior'],1<=lag<=4)
            self.assertEqual(row['either'],lag<=4)
            self.assertEqual(row['veto'],lag==0)
            self.assertFalse(row['regime'])

    def test_closed(self):
        bars=[(1,1,1,1)]*99
        bars[96]=(1,1,.9,.9)
        self.assertTrue(flags(97,{97},bars)['regime'])
        bars[97]=(2,2,2,2)
        self.assertTrue(flags(97,{97},bars)['regime'])
        self.assertFalse(flags(97,{96},bars)['regime'])

    def test_separate(self):
        d=Desk(PAPER,[7])
        d.accounts['base',7].cash=0
        self.assertEqual(d.accounts['half',7].cash,4000)
        self.assertEqual(d.accounts['veto',7].cash,4000)

    def test_cutoff(self):
        for m in ['2026-12','2027-01']:
            with self.assertRaises(ValueError):
                list(rows(None,'BTC',m,'15m'))

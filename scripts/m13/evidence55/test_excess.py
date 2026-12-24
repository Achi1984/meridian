import unittest
from excess import price_path


class Repricing(unittest.TestCase):
    def setUp(self):
        self.bars=[[100,100,100,100,1] for _ in range(120)]
        self.events=[[0,1,0,100],[1,1,0,100],[2,1,0,100]]

    def check_path(self):
        return price_path(self.bars,100,self.events,100)

    def test_exact_stop(self):
        self.bars[5][1]=110
        self.assertAlmostEqual(self.check_path()['excess'],0)

    def test_gap(self):
        self.bars[5][1]=110
        self.bars[6][0]=114
        self.assertAlmostEqual(self.check_path()['excess'],4.004)

    def test_payment_at_reduction(self):
        for row in self.bars[45:60]:
            row[4]=2
        self.bars[59][3]=105
        self.events[1][2]=-.003
        self.events[2][2]=-.004
        r=self.check_path()
        self.assertEqual(r['partial'],60)
        self.assertAlmostEqual(r['funding_cost'],.5)
        self.assertAlmostEqual(r['partial_vs_stop'],-5)

    def test_funding_next_minute(self):
        self.events[1][2]=-.005
        self.assertEqual(self.check_path()['partial'],61)
        self.bars[60][1]=110
        self.assertIsNone(self.check_path()['partial'])

    def test_missing_event(self):
        del self.events[1]
        with self.assertRaises(ValueError):
            self.check_path()

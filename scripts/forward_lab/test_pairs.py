import unittest
from pairs import replay, BAR, DAY, trade, START, END
from forward import bounds


class StudyTest(unittest.TestCase):
    def setUp(self):
        self.bars=[dict(time=i*BAR,open=100,close=100,volume=1,high=100,low=100)
                   for i in range(120)]
        self.btc=[b.copy() for b in self.bars]
        self.btc[99].update(close=102,high=102)
        self.rates={i*32*BAR:0 for i in range(4)}

    def test_tail_and_split(self):
        self.assertEqual(len(replay(self.btc,self.bars,self.rates,100)),6)
        self.assertFalse(replay(self.btc,self.bars,self.rates,100,[106]))
        self.assertFalse(replay(self.btc[:106],self.bars[:106],self.rates,100))

    def test_preentry(self):
        self.bars[100].update(high=500,low=1)
        self.bars[104].update(open=99,low=99)
        rows=replay(self.btc,self.bars,self.rates,100)
        self.assertTrue(all(r['mfe']<=10 for r in rows if r['delay']))
        self.assertEqual(rows[0]['reason'],'intrabar_only')

    def test_next_open(self):
        self.bars[100].update(close=101,high=101)
        self.bars[101].update(open=100.25,high=100.25)
        r=trade(self.bars,self.rates,100,'lag',1,0,False)
        self.assertEqual(r['reason'],'gave_back')
        self.assertAlmostEqual(r['exit_test'],1.09825)
        self.assertAlmostEqual(r['net'],-1.4)

    def test_gap(self):
        self.rates.pop(0)
        with self.assertRaises(ValueError):
            replay(self.btc,self.bars,self.rates,100)

    def test_range(self):
        self.assertEqual(bounds(START+7*BAR+119999)[1],START+6*BAR)
        self.assertEqual(bounds(END+DAY)[1],END)

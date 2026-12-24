import unittest
from weekly import BAR, DAY, WEEK, FIRST, MONDAYS, COINS, score


class MondayTests(unittest.TestCase):
    def setUp(self):
        self.bars={c:{FIRST-BAR-DAY:100,FIRST-BAR:101,FIRST:50}
                   for c in COINS+['ETH','BTC']}
        for c in COINS[:8]+['ETH']:
            self.bars[c][FIRST-BAR]=102

    def test_strict_outperformance(self):
        self.assertEqual(score(self.bars,FIRST)['alert'],1)
        self.bars[COINS[7]][FIRST-BAR]=101
        self.assertEqual(score(self.bars,FIRST)['alert'],0)

    def test_no_future(self):
        before=score(self.bars,FIRST)
        self.bars['ETH'][FIRST]=999
        self.assertEqual(score(self.bars,FIRST),before)
        self.bars['ETH'][FIRST-BAR]=101
        self.assertEqual(score(self.bars,FIRST)['alert'],0)

    def test_full_weeks(self):
        self.assertEqual(len(MONDAYS),99)
        for t in (FIRST-WEEK,FIRST+DAY,MONDAYS[-1]+WEEK,1798761600000):
            with self.assertRaises(ValueError):
                score(self.bars,t)

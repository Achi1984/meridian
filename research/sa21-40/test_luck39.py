import unittest
from luck39 import run, probability, compounded


class Luck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = run()

    def test_math(self):
        self.assertEqual(probability(2, 1), .75)
        self.assertAlmostEqual(compounded(126), .9999**126-1)
        self.assertEqual(round(self.x['one_in']), 30070)
        self.assertEqual([round(x,2) for x in self.x['family_prob_pct'].values()],
                         [0.,28.29,63.13,81.04])

    def test_winner(self):
        a,b = self.x['first'],self.x['second']
        self.assertEqual([a['wins'],b['wins'],a['peak_day'],a['trough_day']],[158,119,59,77])
        self.assertGreater(min(a['wins_per_21_days']),10)
        self.assertEqual([round(z[k],2) for z in [a,b] for k in ['return_pct','sharpe','drawdown_pct']],
                         [87.28,4.16,-5.91,-14.15,-.88,-25.89])

    def test_ranks(self):
        self.assertEqual([self.x['first_winner_second_rank'],self.x['second_winner_first_rank']],[7934,7147])
        self.assertEqual(list(self.x['first_counts'].values()),[4715,453,102,17,1])
        self.assertEqual([round(self.x[k]) for k in ['post_pick_usd','full_history_usd','hindsight_usd']],
                         [8585,16077,36504])

    def test_groups(self):
        self.assertEqual([(round(g['first_mean_pct'],2),round(g['second_mean_pct'],2),g['second_up'])
                          for g in self.x['groups'].values()],
                         [(87.28,-14.15,0),(67.91,.37,4),(51.56,2.14,54),(31.11,.09,486),(.10,-.05,4703)])

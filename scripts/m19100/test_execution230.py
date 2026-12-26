import unittest
from execution230 import audit,fixture
from history import LOCK


class Execution(unittest.TestCase):
    def test_published(self):
        rows,signals=fixture()
        self.assertEqual((len(rows),len(signals)),(24,123))
        stats={(r['sample'],r['metric']):r for r in audit(rows,signals)}
        self.assertAlmostEqual(stats['snapshot','spread']['median'],.92383,6)
        self.assertEqual(stats['snapshot','displayed_both_1_ge1000']['total'],0)
        self.assertEqual(stats['snapshot','displayed_both_20_ge1000']['total'],24)
        self.assertEqual(stats['planned_entry','book_in_same_minute']['total'],0)
        for k,r in stats.items():
            if k[0]=='archive':
                self.assertEqual(r['n'],0)
                self.assertIsNone(r['median'])

    def test_boundaries(self):
        row=(10,11,30,40,1200,1000)
        result=audit([(60001,*row),(300001,*row)],[1])
        values={(r['sample'],r['metric']):r['total'] for r in result}
        self.assertEqual(values['signal','book_in_same_minute'],0)
        self.assertEqual(values['planned_entry','exact_book'],1)
        self.assertEqual(values['snapshot','displayed_both_20_ge1000'],2)

    def test_duplicate_crossed_and_lock(self):
        rows,ts=fixture()
        for bad in [rows[:1]*2,[(1,12,11,10,10,20,20),rows[1]],rows+[(LOCK,*rows[0][1:])]]:
            with self.assertRaises(ValueError):
                audit(bad,ts)

import unittest
from collections import Counter
import rank22 as r


class Historical(unittest.TestCase):
    def test_scopes(self):
        rows=list(r.history())
        self.assertEqual(Counter(x['group'] for x in rows),{
            'RE':51,'M20':24,'M21-core':2,'M21-trend':5,'M21-scan':2,
            'M21-mix':7,'M21-yield':2})
        self.assertEqual(len(set((x['group'],x['model']) for x in rows)),len(rows))
        self.assertEqual({x['model'] for x in rows if 'rank' not in x},{'RE134','static40','equal'})
        self.assertFalse(any(x.get('passed')==x['cases'] for x in rows))
        self.assertEqual(sum(int(x['cases']) for x in rows),720)

    def test_collapse(self):
        rows=[x for x in r.history() if x['group']=='M21-mix']
        self.assertEqual([x['model'] for x in rows[:2]],['cap','base'])
        self.assertEqual([x['passed'] for x in rows[:2]],[4,4])
        self.assertNotIn('day1',[x['model'] for x in rows])
        self.assertNotIn('mix',[x['model'] for x in rows])

    def test_reject_incomplete_or_duplicate_grid(self):
        rows=r.read('m21/scores.csv')
        for data in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[-1]]):
            with self.assertRaises(ValueError):
                r.grid(data)

    def test_reject_unequal_replay(self):
        for v in (1.1,float('nan')):
            with self.assertRaises(ValueError):
                r.reconcile({1:{'a':v}},{1:{'b':1}},[('a','b')])

    def test_casewise_calmar(self):
        out=r.aggregate('test','a','','synthetic',{
            1:dict(cagr_pct=9,dd_pct=4,net=150),
            2:dict(cagr_pct=15,dd_pct=10,net=270)})
        self.assertEqual(out['min_calmar'],1.5)

import unittest
from rank import KEYS, rank, cases, name_of, numeric


class HistoricalRank(unittest.TestCase):
    def test_strict_cases(self):
        data={k:(n,2*n,3*n,1) for n,k in enumerate(KEYS,1)}
        d=cases(data)
        self.assertEqual((d['min_net'],d['max_dd_pct'],d['min_without5weeks']),(1,8,3))
        self.assertEqual(d['late_14'],4)
        del data[KEYS[0]]
        with self.assertRaises(ValueError):
            cases(data)

    def test_aliases(self):
        self.assertEqual(name_of('m20121/outcomes.csv',dict(base='fixed',model='hold')),'fixed')
        self.assertEqual(name_of('m20121/outcomes.csv',dict(base='defensive',model='static')),'defensive_exit')
        self.assertNotEqual(name_of('m2081/gates.csv',dict(model='cash')),
                            name_of('m2061/comparison.csv',dict(model='cash')))

    def test_sort(self):
        rows=[dict(model=m,k=v) for m,v in [('B',2),('A',2),('C',-1)]]
        self.assertEqual([x['model'] for x in rank(rows,'k')],list('ABC'))
        with self.assertRaises(ValueError):
            rank(rows+rows,'k')
        with self.assertRaises(ValueError):
            numeric('nan')
